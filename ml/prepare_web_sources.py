"""Build provenance-verified COCO dataset from inspected Wikimedia Commons web hazard images."""

import argparse
from collections import defaultdict
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from prepare_batteries import sha256, write_json

BASE1 = Path(".tools/datasets/web_candidates")
BASE2 = Path(".tools/datasets/web_candidates_extra")

KEEP = {
    "li_ion_cell": {
        "b1": [1, 2, 4, 5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19, 20, 21, 24, 95],
        "b2": [1, 4, 6, 8, 9, 10, 13, 14, 15, 16, 21, 24, 28, 29],
    },
    "pouch_battery": {
        "b1": [
            1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20,
            21, 22, 23, 24, 25, 26, 28, 29, 30, 31, 32, 34, 35, 36, 37, 38, 40,
            42, 43, 44, 45, 46, 47, 48, 49, 51, 52, 53, 54, 55, 57, 58, 59, 60,
            61, 62, 63, 64, 65, 66, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78,
            79, 80,
        ],
        "b2": [5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16, 17, 19, 20, 21, 22, 24, 25, 26, 35, 36, 37, 38, 39, 42, 43, 44, 45, 46, 47, 48],
        "pb_pouch": [59, 60, 63, 68, 69, 72, 73],
    },
    "vape_device": {
        "b1": [
            2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 15, 16, 19, 24, 30, 31, 33,
            34, 35, 36, 37, 38, 39, 40, 44, 46, 49, 50, 51, 52, 53, 55, 56, 57,
            58, 60, 61, 62, 64, 66, 70, 72, 73, 82, 83, 84, 85, 86, 88, 89, 90,
            91, 92, 93, 94, 96, 105, 107, 108,
        ],
        "b2": [1, 4, 5, 6, 7, 8, 11, 13, 15, 17, 18, 19, 20, 21, 23, 24, 25, 30, 31, 44, 45],
    },
    "powerbank": {
        "b1": [
            2, 3, 4, 5, 6, 7, 8, 10, 11, 12, 16, 17, 18, 19, 21, 22, 23, 24, 27,
            28, 29, 32, 33, 35, 36, 37, 38, 40, 41, 42, 43, 44, 45, 46, 47, 48,
            49, 50, 51, 52, 53, 54, 55, 57, 58, 64, 65, 66, 67, 76, 77, 78, 79,
            80, 83, 84, 85, 86, 87, 88, 89, 90, 92, 93, 94, 95, 96, 97, 98, 99,
            100, 101, 102, 104, 105, 106, 107, 108, 109, 110,
        ],
        "b2": [17, 22, 31, 32, 33, 41, 42, 43, 44, 45, 46, 47, 48],
    },
}

# Tightened & multi-object fractional [x1, y1, x2, y2] boxes verified from 10%-grid sheets.
BOX_OVERRIDES = {
    "li_ion_cell_001.jpg": [[0.15, 0.04, 0.30, 0.68], [0.10, 0.65, 0.61, 0.86], [0.63, 0.44, 0.77, 0.85]],
    "li_ion_cell_002.jpg": [[0.10, 0.14, 0.50, 0.48], [0.43, 0.25, 0.87, 0.56]],
    "li_ion_cell_005.jpg": [
        [0.01, 0.25, 0.10, 0.70], [0.10, 0.25, 0.19, 0.70], [0.19, 0.25, 0.27, 0.70],
        [0.27, 0.25, 0.35, 0.70], [0.35, 0.25, 0.43, 0.70], [0.43, 0.25, 0.51, 0.70],
        [0.51, 0.25, 0.60, 0.70], [0.60, 0.25, 0.68, 0.70], [0.68, 0.25, 0.76, 0.70],
        [0.76, 0.25, 0.86, 0.70], [0.86, 0.25, 0.96, 0.70],
    ],
    "li_ion_cell_010.jpg": [
        [0.08, 0.10, 0.25, 0.82], [0.24, 0.10, 0.40, 0.82], [0.40, 0.10, 0.56, 0.82],
        [0.56, 0.16, 0.73, 0.82], [0.73, 0.15, 0.90, 0.82],
    ],
    "li_ion_cell_011.jpg": [[0.08, 0.11, 0.47, 0.87], [0.45, 0.04, 0.82, 0.91]],
    "li_ion_cell_013.jpg": [[0.46, 0.17, 0.56, 0.61]],
    "li_ion_cell_018.jpg": [[0.02, 0.02, 0.34, 0.82], [0.20, 0.25, 0.95, 0.84]],
    "li_ion_cell_019.jpg": [[0.43, 0.02, 0.82, 0.94]],
    "li_ion_cell_024.jpg": [[0.25, 0.03, 0.42, 0.94], [0.50, 0.07, 0.67, 0.94]],
    "li_ion_cell_095.jpg": [[0.15, 0.05, 0.85, 0.95]],
    "li_ion_cell_x_001.jpg": [[0.04, 0.05, 0.40, 0.94]],
    "li_ion_cell_x_004.jpg": [[0.11, 0.44, 0.24, 0.80], [0.24, 0.44, 0.38, 0.80], [0.38, 0.44, 0.52, 0.80], [0.52, 0.44, 0.66, 0.80]],
    "li_ion_cell_x_006.jpg": [[0.04, 0.02, 0.92, 0.42], [0.04, 0.44, 0.94, 0.84]],
    "li_ion_cell_x_008.jpg": [[0.29, 0.14, 0.39, 0.72], [0.39, 0.14, 0.50, 0.72], [0.50, 0.14, 0.61, 0.72]],
    "li_ion_cell_x_009.jpg": [[0.12, 0.44, 0.28, 0.84], [0.38, 0.44, 0.54, 0.84], [0.54, 0.44, 0.70, 0.84]],
    "li_ion_cell_x_013.jpg": [[0.48, 0.29, 0.90, 0.95]],
    "li_ion_cell_x_014.jpg": [[0.18, 0.10, 0.56, 0.87]],
    "li_ion_cell_x_015.jpg": [[0.07, 0.45, 0.62, 0.72], [0.60, 0.24, 0.89, 0.68], [0.39, 0.06, 0.79, 0.22]],
    "li_ion_cell_x_016.jpg": [[0.04, 0.06, 0.40, 0.65], [0.26, 0.31, 0.86, 0.78]],
    "li_ion_cell_x_021.jpg": [[0.08, 0.12, 0.42, 0.90], [0.55, 0.12, 0.89, 0.90]],
    "li_ion_cell_x_028.jpg": [[0.11, 0.38, 0.34, 0.82], [0.47, 0.05, 0.66, 0.64], [0.68, 0.29, 0.92, 0.81], [0.30, 0.54, 0.77, 0.88]],

    "pouch_battery_004.jpg": [[0.36, 0.35, 0.80, 0.68]],
    "pouch_battery_007.jpg": [[0.15, 0.08, 0.86, 0.78]],
    "pouch_battery_008.jpg": [[0.44, 0.25, 0.80, 0.65]],
    "pouch_battery_009.jpg": [[0.28, 0.24, 0.48, 0.62], [0.45, 0.16, 0.66, 0.56]],
    "pouch_battery_011.jpg": [[0.11, 0.08, 0.82, 0.89]],
    "pouch_battery_012.jpg": [[0.26, 0.08, 0.48, 0.86]],
    "pouch_battery_013.jpg": [[0.20, 0.08, 0.56, 0.89]],
    "pouch_battery_014.jpg": [[0.07, 0.10, 0.50, 0.82], [0.54, 0.16, 0.91, 0.78]],
    "pouch_battery_015.jpg": [[0.06, 0.04, 0.90, 0.54]],
    "pouch_battery_016.jpg": [[0.26, 0.10, 0.70, 0.75]],
    "pouch_battery_017.jpg": [[0.07, 0.06, 0.46, 0.44], [0.46, 0.08, 0.73, 0.28], [0.10, 0.50, 0.27, 0.84], [0.27, 0.46, 0.45, 0.78], [0.44, 0.46, 0.78, 0.84]],
    "pouch_battery_018.jpg": [[0.24, 0.02, 0.54, 0.42], [0.54, 0.06, 0.76, 0.24], [0.26, 0.50, 0.39, 0.83], [0.40, 0.44, 0.57, 0.78], [0.58, 0.46, 0.84, 0.80]],
    "pouch_battery_020.jpg": [[0.25, 0.20, 0.46, 0.64], [0.56, 0.20, 0.77, 0.64]],
    "pouch_battery_021.jpg": [[0.20, 0.34, 0.96, 0.80]],
    "pouch_battery_022.jpg": [[0.20, 0.22, 0.65, 0.78]],
    "pouch_battery_023.jpg": [[0.20, 0.15, 0.75, 0.78]],
    "pouch_battery_035.jpg": [[0.02, 0.08, 0.96, 0.94]],
    "pouch_battery_042.jpg": [[0.03, 0.02, 0.93, 0.70]],
    "pouch_battery_047.jpg": [[0.10, 0.40, 0.92, 0.78]],
    "pouch_battery_054.jpg": [[0.70, 0.02, 0.99, 0.30]],
    "pouch_battery_x_019.jpg": [[0.12, 0.03, 0.82, 0.50]],
    "pouch_battery_x_020.jpg": [[0.36, 0.40, 0.82, 0.82]],
    "pouch_battery_x_021.jpg": [[0.36, 0.40, 0.82, 0.82]],
    "pouch_battery_x_022.jpg": [[0.36, 0.40, 0.82, 0.82]],
    "pouch_battery_x_026.jpg": [[0.39, 0.16, 0.87, 0.74]],
    "pouch_battery_x_035.jpg": [[0.05, 0.24, 0.46, 0.80]],
    "pouch_battery_x_039.jpg": [[0.08, 0.12, 0.84, 0.80]],
    "pouch_battery_x_042.jpg": [[0.24, 0.05, 0.81, 0.39]],
    "pouch_battery_x_047.jpg": [[0.04, 0.22, 0.51, 0.90]],
    "powerbank_059.jpg": [[0.08, 0.30, 0.90, 0.68]],
    "powerbank_060.jpg": [[0.01, 0.14, 0.74, 0.86]],
    "powerbank_063.jpg": [[0.34, 0.10, 0.92, 0.88]],
    "powerbank_068.jpg": [[0.01, 0.25, 0.85, 0.80]],
    "powerbank_069.jpg": [[0.01, 0.05, 0.83, 0.92]],
    "powerbank_072.jpg": [[0.12, 0.48, 0.74, 0.74]],
    "powerbank_073.jpg": [[0.08, 0.08, 0.88, 0.76]],

    "vape_device_006.jpg": [[0.38, 0.40, 0.56, 0.60]],
    "vape_device_007.jpg": [[0.08, 0.18, 0.22, 0.78], [0.22, 0.25, 0.36, 0.76], [0.39, 0.31, 0.51, 0.78], [0.55, 0.27, 0.70, 0.79], [0.76, 0.40, 0.88, 0.82]],
    "vape_device_009.jpg": [[0.16, 0.15, 0.78, 0.75]],
    "vape_device_011.jpg": [[0.33, 0.25, 0.62, 0.66]],
    "vape_device_012.jpg": [[0.08, 0.08, 0.52, 0.91], [0.42, 0.08, 0.89, 0.90]],
    "vape_device_019.jpg": [[0.06, 0.32, 0.95, 0.62]],
    "vape_device_024.jpg": [[0.34, 0.18, 0.62, 0.78]],
    "vape_device_030.jpg": [[0.22, 0.34, 0.64, 0.52]],
    "vape_device_033.jpg": [[0.36, 0.22, 0.64, 0.75]],
    "vape_device_034.jpg": [[0.01, 0.24, 0.94, 0.60]],
    "vape_device_035.jpg": [[0.20, 0.05, 0.31, 0.78], [0.33, 0.26, 0.42, 0.74], [0.42, 0.01, 0.58, 0.98], [0.60, 0.28, 0.69, 0.76]],
    "vape_device_037.jpg": [[0.10, 0.26, 0.32, 0.88], [0.27, 0.20, 0.42, 0.86], [0.44, 0.20, 0.56, 0.86], [0.54, 0.22, 0.72, 0.84], [0.64, 0.26, 0.83, 0.86], [0.74, 0.34, 0.96, 0.88]],
    "vape_device_038.jpg": [
        [0.10, 0.44, 0.17, 0.95], [0.18, 0.39, 0.24, 0.95], [0.25, 0.35, 0.32, 0.95],
        [0.32, 0.35, 0.39, 0.95], [0.39, 0.35, 0.46, 0.95], [0.47, 0.24, 0.54, 0.95],
        [0.54, 0.16, 0.62, 0.95], [0.62, 0.15, 0.70, 0.95], [0.70, 0.10, 0.78, 0.95],
        [0.78, 0.02, 0.88, 0.96],
    ],
    "vape_device_040.jpg": [[0.30, 0.05, 0.44, 0.95]],
    "vape_device_044.jpg": [[0.12, 0.08, 0.86, 0.66]],
    "vape_device_046.jpg": [[0.66, 0.18, 0.90, 0.72]],
    "vape_device_049.jpg": [[0.78, 0.04, 0.92, 0.96]],
    "vape_device_051.jpg": [[0.38, 0.18, 0.54, 0.80]],
    "vape_device_052.jpg": [[0.34, 0.46, 0.74, 0.68], [0.40, 0.56, 0.84, 0.80]],
    "vape_device_053.jpg": [[0.03, 0.12, 0.33, 0.94], [0.34, 0.15, 0.66, 0.94], [0.67, 0.22, 0.83, 0.94], [0.83, 0.03, 0.97, 0.95]],
    "vape_device_055.jpg": [
        [0.06, 0.34, 0.16, 0.96], [0.15, 0.26, 0.25, 0.96], [0.22, 0.04, 0.32, 0.94],
        [0.32, 0.28, 0.41, 0.94], [0.39, 0.16, 0.48, 0.94], [0.47, 0.04, 0.57, 0.94],
        [0.56, 0.14, 0.66, 0.92], [0.66, 0.20, 0.72, 0.88], [0.73, 0.14, 0.80, 0.88],
        [0.81, 0.06, 0.88, 0.86], [0.89, 0.04, 0.96, 0.86],
    ],
    "vape_device_058.jpg": [[0.12, 0.38, 0.31, 0.75], [0.32, 0.20, 0.56, 0.75], [0.57, 0.28, 0.78, 0.75]],
    "vape_device_062.jpg": [
        [0.06, 0.26, 0.26, 0.78], [0.18, 0.08, 0.37, 0.86], [0.32, 0.10, 0.41, 0.75],
        [0.40, 0.10, 0.48, 0.82], [0.48, 0.16, 0.61, 0.74], [0.60, 0.16, 0.78, 0.74],
        [0.78, 0.16, 0.94, 0.68],
    ],
    "vape_device_064.jpg": [[0.22, 0.02, 0.40, 0.86]],
    "vape_device_066.jpg": [[0.10, 0.48, 0.90, 0.70]],
    "vape_device_070.jpg": [[0.26, 0.54, 0.76, 0.84], [0.46, 0.02, 0.58, 0.86]],
    "vape_device_073.jpg": [[0.30, 0.34, 0.82, 0.78]],
    "vape_device_082.jpg": [[0.44, 0.14, 0.92, 0.76]],
    "vape_device_083.jpg": [[0.44, 0.03, 0.66, 0.96]],
    "vape_device_084.jpg": [[0.14, 0.18, 0.78, 0.76]],
    "vape_device_085.jpg": [[0.22, 0.14, 0.82, 0.96]],
    "vape_device_086.jpg": [[0.48, 0.12, 0.64, 0.98]],
    "vape_device_088.jpg": [[0.34, 0.06, 0.62, 0.95]],
    "vape_device_089.jpg": [[0.28, 0.42, 0.82, 0.64]],
    "vape_device_090.jpg": [[0.02, 0.08, 0.96, 0.98]],
    "vape_device_091.jpg": [[0.18, 0.44, 0.68, 0.68]],
    "vape_device_092.jpg": [[0.24, 0.30, 0.76, 0.68]],
    "vape_device_093.jpg": [[0.34, 0.24, 0.58, 0.72]],
    "vape_device_094.jpg": [[0.20, 0.38, 0.74, 0.62]],
    "vape_device_096.jpg": [[0.31, 0.02, 0.42, 0.96], [0.56, 0.12, 0.65, 0.94]],
    "vape_device_107.jpg": [[0.08, 0.26, 0.90, 0.42], [0.06, 0.46, 0.88, 0.64]],
    "vape_device_108.jpg": [[0.22, 0.30, 0.74, 0.54], [0.42, 0.36, 0.91, 0.66]],
    "vape_device_x_019.jpg": [[0.44, 0.08, 0.54, 0.68]],
    "vape_device_x_020.jpg": [[0.12, 0.32, 0.58, 0.48]],
    "vape_device_x_021.jpg": [[0.42, 0.26, 0.56, 0.54]],
    "vape_device_x_023.jpg": [[0.05, 0.56, 0.56, 0.78]],
    "vape_device_x_024.jpg": [[0.02, 0.02, 0.96, 0.14], [0.42, 0.24, 0.98, 0.38], [0.26, 0.48, 0.92, 0.64], [0.48, 0.76, 0.88, 0.90]],
    "vape_device_x_025.jpg": [[0.30, 0.20, 0.64, 0.82]],
    "vape_device_x_030.jpg": [[0.24, 0.18, 0.72, 0.80]],
    "vape_device_x_031.jpg": [[0.34, 0.26, 0.62, 0.68]],

    "powerbank_002.jpg": [[0.02, 0.20, 0.22, 0.96], [0.18, 0.12, 0.44, 0.84], [0.36, 0.08, 0.60, 0.70], [0.51, 0.02, 0.72, 0.58], [0.64, 0.02, 0.82, 0.48]],
    "powerbank_006.jpg": [[0.10, 0.22, 0.52, 0.84]],
    "powerbank_007.jpg": [[0.20, 0.26, 0.64, 0.64], [0.50, 0.40, 0.98, 0.86]],
    "powerbank_008.jpg": [[0.06, 0.22, 0.44, 0.74]],
    "powerbank_010.jpg": [[0.10, 0.18, 0.52, 0.56]],
    "powerbank_016.jpg": [[0.16, 0.12, 0.80, 0.88]],
    "powerbank_021.jpg": [[0.06, 0.16, 0.42, 0.88]],
    "powerbank_023.jpg": [[0.16, 0.20, 0.72, 0.56]],
    "powerbank_024.jpg": [[0.62, 0.30, 0.84, 0.74]],
    "powerbank_029.jpg": [[0.46, 0.04, 0.74, 0.44]],
    "powerbank_037.jpg": [[0.10, 0.08, 0.48, 0.92], [0.34, 0.10, 0.90, 0.44]],
    "powerbank_102.jpg": [[0.08, 0.10, 0.52, 0.54], [0.38, 0.26, 0.84, 0.80]],
    "powerbank_105.jpg": [[0.22, 0.04, 0.66, 0.44]],
    "powerbank_x_017.jpg": [[0.14, 0.28, 0.86, 0.78]],
    "powerbank_x_022.jpg": [[0.08, 0.22, 0.48, 0.68]],
    "powerbank_x_041.jpg": [[0.68, 0.36, 0.92, 0.76]],
    "powerbank_x_042.jpg": [[0.52, 0.50, 0.86, 0.84]],
    "powerbank_x_043.jpg": [[0.30, 0.56, 0.52, 0.82]],
    "powerbank_x_046.jpg": [[0.02, 0.12, 0.26, 0.88], [0.25, 0.12, 0.49, 0.88], [0.49, 0.12, 0.72, 0.88], [0.76, 0.12, 0.96, 0.88]],
    "powerbank_x_048.jpg": [[0.14, 0.40, 0.64, 0.84]],
}


def session_key(rec):
    artist = re.sub(r"[^a-z0-9]+", "_", str(rec.get("artist") or "unknown").lower()).strip("_")[:24] or "unknown"
    title = re.sub(r"^File:", "", str(rec.get("title") or "")).lower()
    stem = re.sub(r"\.[a-z0-9]+$", "", title)
    stem = re.sub(r"[\s_-]*(\(?\d+\)?|\d{2,4})$", "", stem)
    stem = re.sub(r"[^a-z0-9]+", "_", stem).strip("_")[:24] or "item"
    return f"wm:{artist}:{stem}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".tools/datasets/reviewed-sources/web-hazards-v1"))
    args = parser.parse_args()

    img_out = args.output / "images"
    img_out.mkdir(parents=True, exist_ok=True)
    cats = [
        {"id": 0, "name": "li_ion_cell"},
        {"id": 1, "name": "pouch_battery"},
        {"id": 2, "name": "vape_device"},
        {"id": 3, "name": "powerbank"},
    ]
    cat_id_map = {c["name"]: c["id"] for c in cats}

    images, annotations, records = [], [], {}
    seen_sha = set()
    img_id = 0
    ann_id = 0
    counts = defaultdict(int)

    for cls, groups in KEEP.items():
        for tag, ids in groups.items():
            src_cls = "powerbank" if tag == "pb_pouch" else cls
            base = BASE2 / src_cls if tag == "b2" else BASE1 / src_cls
            cands = {r["file"]: r for r in json.loads((base / "candidates.json").read_text(encoding="utf-8"))}
            prefix = f"{src_cls}_x_" if tag == "b2" else f"{src_cls}_"
            for i in ids:
                fn = f"{prefix}{i:03d}.jpg"
                rec = cands[fn]
                src_img = base / "images" / fn
                out_name = f"web_{cls}_{fn}"
                dst_img = img_out / out_name
                with Image.open(src_img) as im:
                    im = ImageOps.exif_transpose(im).convert("RGB")
                    w, h = im.size
                    im.save(dst_img, "JPEG", quality=93)
                digest = sha256(dst_img)
                if digest in seen_sha:
                    dst_img.unlink()
                    continue
                seen_sha.add(digest)

                if fn in BOX_OVERRIDES:
                    boxes = [
                        [round(x1 * w, 1), round(y1 * h, 1), round((x2 - x1) * w, 1), round((y2 - y1) * h, 1)]
                        for x1, y1, x2, y2 in BOX_OVERRIDES[fn]
                    ]
                else:
                    bx, by, bw, bh = rec["bbox"]
                    boxes = [[float(bx), float(by), float(min(w - bx, bw)), float(min(h - by, bh))]]

                valid_boxes = [b for b in boxes if b[2] >= 4 and b[3] >= 4 and b[0] >= 0 and b[1] >= 0]
                if not valid_boxes:
                    dst_img.unlink()
                    continue

                img_id += 1
                images.append({"id": img_id, "file_name": out_name, "width": w, "height": h})
                for b in valid_boxes:
                    ann_id += 1
                    annotations.append({
                        "id": ann_id,
                        "image_id": img_id,
                        "category_id": cat_id_map[cls],
                        "bbox": b,
                        "area": b[2] * b[3],
                        "iscrowd": 0,
                    })
                sess = session_key(rec)
                records[out_name] = {
                    "sha256": digest,
                    "specimens": [sess],
                    "session": sess,
                    "environment": "wikimedia-commons diverse real photos",
                    "orientation": "varied",
                    "image_kind": "real_hazard_web",
                    "scene_kind": "multi_object" if len(valid_boxes) > 1 else "single_object",
                    "rights_verified": True,
                    "boxes_verified": True,
                    "license": rec.get("license"),
                    "artist": rec.get("artist"),
                    "page_url": rec.get("page_url"),
                    "title": rec.get("title"),
                }
                counts[cls] += 1

    coco_path = args.output / "coco.json"
    write_json(coco_path, {"images": images, "annotations": annotations, "categories": cats})
    write_json(args.output / "source.json", {
        "source_id": "web-hazards-commons-v1",
        "record_url": "https://commons.wikimedia.org",
        "license": "CC-BY-SA-4.0 / CC-BY-4.0 / CC0 / Public domain (per-image metadata preserved)",
        "attribution": "Wikimedia Commons authors (per-image artist and license retained in source manifest)",
        "provenance": "Visually curated Wikimedia Commons photographs across cylindrical Li-ion cells, pouch batteries, vapes, and powerbanks with contact-sheet and coordinate-grid box verification.",
        "redistribution_terms": "Retain per-image Creative Commons / Public Domain attribution; local training use only under .tools/datasets.",
        "training_permission_verified": True,
        "purpose": "training_pool",
        "image_dir": "images",
        "annotations": "coco.json",
        "annotation_sha256": sha256(coco_path),
        "class_map": {c["name"]: c["name"] for c in cats},
        "images": records,
    })
    print("Prepared web-hazards-v1:", dict(counts), "total images:", len(images), "boxes:", len(annotations))


if __name__ == "__main__":
    main()
