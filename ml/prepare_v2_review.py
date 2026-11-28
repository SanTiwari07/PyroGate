"""Create review drafts and finalize reviewed source rosters for the existing COCO importer."""

import argparse
from collections import Counter, defaultdict
import csv
from io import BytesIO
from os.path import relpath
from pathlib import Path, PurePosixPath
import random
import zipfile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageOps

from prepare_batteries import sha256, write_json
from prepare_external_e2 import md5
from prepare_seven_class import read


CERBEA = "https://zenodo.org/records/14878726"
REALWASTE = "https://doi.org/10.24432/C5SS4G"
LICENSE = "CC-BY-4.0"
TERMS = "Attribution 4.0 International; retain attribution, license link and change notice."
LINK = "https://creativecommons.org/licenses/by/4.0/"


def terminal_box(data):
    with Image.open(BytesIO(data)) as image:
        rgb = np.asarray(image.convert("RGB"))
    _, _, regions, _ = cv2.connectedComponentsWithStats((rgb.max(axis=2) > 20).astype(np.uint8))
    if len(regions) <= 1:
        raise ValueError("no visible terminal contour")
    x, y, w, h, area = map(int, max(regions[1:], key=lambda row: row[4]))
    # Reject clipped, poorly segmented, or atypical contours for human annotation.
    height, width = rgb.shape[:2]
    if not (350 <= w <= 520 and 350 <= h <= 520 and .55 <= area / (w*h) <= .90
            and x > 0 and y > 0 and x+w < width and y+h < height):
        raise ValueError("terminal contour outside review envelope")
    return [x, y, w, h], width, height


def drafts_cerbea(args):
    root, output = args.input, args.output
    photos, table = root / "images.zip", root / "Data_cells.csv"
    md5(photos, "982d6010bb58bb3565306e8609e392bb")
    md5(table, "92f9cec9fd4967d8ae53b92bc552ccdf")
    with table.open(encoding="utf-8-sig", newline="") as file:
        cells = {row["ID"]: row for row in csv.DictReader(file)}
    reserved = {row["specimen"] for row in read(args.reserve)["files"]}
    output.mkdir(parents=True)
    if len(reserved) != 42:
        raise ValueError("Expected all 42 historical CERBEA specimen IDs")
    images = output / "images"
    images.mkdir()
    by_brand = defaultdict(list)
    for specimen, row in sorted(cells.items()):
        if specimen not in reserved:
            by_brand[row["Brand"]].append(specimen)
    rng = random.Random(2026)
    specimens = [id_ for _, ids in sorted(by_brand.items()) for id_ in rng.sample(ids, min(args.per_brand, len(ids)))]
    drafts, excluded = [], []
    with zipfile.ZipFile(photos) as archive:
        members = set(archive.namelist())
        for specimen in specimens:
            for side in ("A", "C"):
                name = f"{specimen}_{side}.png"
                path = f"out/{name}"
                if path not in members:
                    excluded.append({"file": name, "reason": "missing original view"})
                    continue
                data = archive.read(path)
                try:
                    box, width, height = terminal_box(data)
                except ValueError as error:
                    excluded.append({"file": name, "reason": str(error)})
                    continue
                target = images / name
                target.write_bytes(data)
                drafts.append({"file": name, "width": width, "height": height,
                               "sha256": sha256(target), "bbox": box, "brand": cells[specimen]["Brand"],
                               "model": cells[specimen]["Model"], "specimen": specimen, "view": side})
    write_json(output / "drafts.json", {"candidates": drafts, "excluded": excluded,
                                       "eligible_source_specimens": len(cells.keys() - reserved),
                                       "reserved_specimens": sorted(reserved), "publisher_id": "14878726"})
    contact_sheets(images, [r["file"] for r in drafts], output, {r["file"]: r["bbox"] for r in drafts})
    print(f"{len(drafts)} proposed boxes from {len({r['specimen'] for r in drafts})} specimens; {len(excluded)} excluded views")


def contact_sheets(root, names, output, boxes=None):
    per_page, columns = 36, 6
    for offset in range(0, len(names), per_page):
        page_names = names[offset:offset+per_page]
        page = Image.new("RGB", (columns*160, ((len(page_names)+columns-1)//columns)*129), "#252b29")
        draw = ImageDraw.Draw(page)
        for index, name in enumerate(page_names):
            with Image.open(root / name) as source:
                image = ImageOps.contain(ImageOps.exif_transpose(source).convert("RGB"), (154, 108))
                draw_image = ImageDraw.Draw(image)
                if boxes and name in boxes:
                    x, y, w, h = boxes[name]
                    sx, sy = image.width / source.width, image.height / source.height
                    draw_image.rectangle((x*sx, y*sy, (x+w)*sx, (y+h)*sy), outline="#78fa78", width=1)
            left, top = (index % columns)*160, (index // columns)*129
            page.paste(image, (left, top))
            draw.text((left+3, top+110), name, fill="white")
        page.save(output / f"review-{offset//per_page+1:02}.jpg", quality=89)


def finalize_cerbea(args):
    root = args.input
    draft = read(root / "drafts.json")
    selected = {item for item in args.review.read_text(encoding="utf-8").splitlines() if item}
    candidates = {row["file"]: row for row in draft["candidates"]}
    if not selected or not selected <= candidates.keys():
        raise ValueError("Review must select filename entries in the drafts roster")
    images, records, boxes = [], {}, []
    for index, name in enumerate(sorted(selected), 1):
        row = candidates[name]
        digest = sha256(root / "images" / name)
        if digest != row["sha256"] or row["specimen"] in draft["reserved_specimens"]:
            raise ValueError(f"Image or reservation mismatch: {name}")
        images.append({"id": index, "file_name": name, "width": row["width"], "height": row["height"]})
        x, y, width, height = row["bbox"]
        boxes.append({"id": index, "image_id": index, "category_id": 0, "bbox": [x, y, width, height],
                      "area": width*height, "iscrowd": 0})
        records[name] = {"sha256": digest, "specimens": [f"cerbea:{row['specimen']}"],
                         "session": "cerbea:new-terminal-review:unresolved-capture-block",
                         "environment": "CERBEA terminal bench", "orientation": f"end-on {row['view']}",
                         "image_kind": "real_battery", "scene_kind": "single_object", "rights_verified": True, "boxes_verified": True}
    annotations = root / "coco.json"
    write_json(annotations, {"images": images, "annotations": boxes,
                             "categories": [{"id": 0, "name": "18650_cylindrical"}]})
    write_json(root / "source.json", {
        "source_id": "cerbea-v2-reviewed-terminal", "record_url": CERBEA, "license": LICENSE, "license_url": LINK,
        "attribution": "Daniel Hernández de la Iglesia, Carlos Chinchilla Corbacho, Jorge Zakour Dib, Vidal Alonso Secades and Alfonso José López-Rivero",
        "provenance": "CERBEA original 2023–2024 photographs, new non-test 18650 IDs; reviewed terminal bounding boxes added",
        "redistribution_terms": TERMS, "training_permission_verified": True, "purpose": "review_candidate",
        "image_dir": "images", "annotations": "coco.json", "annotation_sha256": sha256(annotations),
        "class_map": {"18650_cylindrical": "li_ion_cell"}, "images": records,
    })
    print(f"{len(images)} reviewed terminal boxes; {len({r['specimens'][0] for r in records.values()})} cells")


def review_realwaste(args):
    acquisition = read(args.input / "acquisition.json")
    args.output.mkdir(parents=True, exist_ok=True)
    contact_sheets(args.input, [r["file"] for r in acquisition["files"]], args.output)


def finalize_realwaste(args):
    acquisition = read(args.input / "acquisition.json")
    originals = {row["file"]: row["sha256"] for row in acquisition["files"]}
    with args.review.open(encoding="utf-8", newline="") as file:
        selected = list(csv.DictReader(file))
    if not selected or len({row["file"] for row in selected}) != len(selected):
        raise ValueError("Review must identify unique inspected images")
    args.output.mkdir(parents=True, exist_ok=True)
    images, records = [], {}
    for index, row in enumerate(selected, 1):
        name, kind = row["file"], row["negative_kind"]
        source = args.input / name
        digest = sha256(source)
        if digest != originals.get(name):
            raise ValueError(f"Image checksum differs from the original roster: {name}")
        with Image.open(source) as image:
            width, height = image.size
        images.append({"id": index, "file_name": name, "width": width, "height": height})
        # The source identifies neither the physical items nor their capture sessions.
        records[name] = {"sha256": digest, "specimens": [], "session": "realwaste:unresolved-capture-block",
                         "environment": "RealWaste landfill tabletop", "image_kind": "real_packaging",
                         "scene_kind": "single_packaging_item_or_fragment", "negative_kind": kind,
                         "rights_verified": True, "boxes_verified": True, "negative_verified": True,
                         "negative_scope": "battery_free"}
    annotations = args.output / "coco.json"
    write_json(annotations, {"images": images, "annotations": [], "categories": []})
    write_json(args.output / "source.json", {
        "source_id": "realwaste-v2-reviewed-negatives", "record_url": REALWASTE,
        "license": LICENSE, "license_url": LINK, "attribution": "Sam Single, Saeid Iranmanesh and Raad Raad",
        "provenance": "Author-published RealWaste originals; visual battery-free review, item and session IDs unresolved",
        "redistribution_terms": TERMS, "training_permission_verified": True, "purpose": "review_candidate",
        "image_dir": Path(relpath(args.input, args.output)).as_posix(), "annotations": "coco.json", "annotation_sha256": sha256(annotations),
        "class_map": {}, "images": records,
    })
    print(f"{len(images)} reviewed battery-free candidate views")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    cerbea = sub.add_parser("cerbea-draft")
    cerbea.add_argument("input", type=Path)
    cerbea.add_argument("output", type=Path)
    cerbea.add_argument("reserve", type=Path)
    cerbea.add_argument("--per-brand", type=int, default=4)
    cerbea.set_defaults(run=drafts_cerbea)
    final = sub.add_parser("cerbea-reviewed")
    final.add_argument("input", type=Path)
    final.add_argument("review", type=Path)
    final.set_defaults(run=finalize_cerbea)
    real = sub.add_parser("realwaste-contact")
    real.add_argument("input", type=Path)
    real.add_argument("output", type=Path)
    real.set_defaults(run=review_realwaste)
    negatives = sub.add_parser("realwaste-reviewed")
    negatives.add_argument("input", type=Path)
    negatives.add_argument("review", type=Path)
    negatives.add_argument("output", type=Path)
    negatives.set_defaults(run=finalize_realwaste)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
