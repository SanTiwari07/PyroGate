"""Prepare prediction-blind external E2 cohorts from verified publisher archives."""

import argparse
from collections import defaultdict
import csv
import hashlib
from io import BytesIO
from pathlib import Path, PurePosixPath
import random
import tarfile
import zipfile

import cv2
import numpy as np
from PIL import Image, ImageOps

from audit_recybat24 import ARCHIVE_SHA256
from prepare_batteries import CLASSES, sha256, validate, write_json


DEVICE_IDS = {
    "0465", "0108", "0062", "0244", "0211", "0203", "0118", "0103", "0408", "0430",
    "0069", "0525", "0543", "0200", "0205", "0435", "0416", "0175", "0466", "0361", "0480",
}


def md5(path, expected):
    with path.open("rb") as file:
        if hashlib.file_digest(file, "md5").hexdigest() != expected:
            raise ValueError(f"Publisher checksum mismatch: {path}")


def signature(image):
    gray = image.convert("L")
    grid = np.asarray(gray.resize((9, 8), Image.Resampling.LANCZOS))
    bits = int.from_bytes(np.packbits(grid[:, :-1] > grid[:, 1:]).tobytes())
    return bits, np.asarray(gray.resize((24, 24), Image.Resampling.LANCZOS), dtype=np.int16)


def near(left, right):
    return (left[0] ^ right[0]).bit_count() <= 3 and np.abs(left[1] - right[1]).mean() <= 2


def development_index(root, manifest):
    import json
    full, crops, digests = [], [], set()
    for split, definition in manifest["splits"].items():
        boxes = defaultdict(list)
        coco = json.loads((root / "annotations" / f"instances_{split}2017.json").read_text(encoding="utf-8"))
        for annotation in coco["annotations"]:
            boxes[annotation["image_id"]].append(annotation["bbox"])
        for record in coco["images"]:
            with Image.open(root / f"{split}2017" / record["file_name"]) as source:
                image = ImageOps.exif_transpose(source)
                full.append(signature(image))
                for x, y, width, height in boxes[record["id"]]:
                    crops.append(signature(image.crop((x, y, x + width, y + height))))
        digests.update(row["sha256"] for row in definition["files"])
    return full, crops, digests


def cerbea(sources):
    root = sources / "14878726"
    images, metadata = root / "images.zip", root / "Data_cells.csv"
    md5(images, "982d6010bb58bb3565306e8609e392bb")
    md5(metadata, "92f9cec9fd4967d8ae53b92bc552ccdf")
    with metadata.open(encoding="utf-8-sig", newline="") as file:
        identities = {r["ID"]: r for r in csv.DictReader(file)}
    with zipfile.ZipFile(images) as archive:
        groups = defaultdict(list)
        for name in sorted(archive.namelist()):
            if name.endswith("_A.png"):
                specimen = PurePosixPath(name).stem.split("_")[0]
                groups[identities[specimen]["Brand"]].append((specimen, name))
        rng = random.Random(42)
        for brand, names in sorted(groups.items()):
            for specimen, name in rng.sample(names, min(3, len(names))):
                data = archive.read(name)
                with Image.open(BytesIO(data)) as image:
                    mask = (np.asarray(image.convert("RGB")).max(axis=2) > 20).astype(np.uint8)
                _, _, components, _ = cv2.connectedComponentsWithStats(mask)
                x, y, width, height, _ = map(int, max(components[1:], key=lambda row: row[4]))
                if not (350 <= width <= 520 and 350 <= height <= 520):
                    raise ValueError(f"Outlying terminal outline requires review: {name}")
                yield data, name, specimen, [x, y, width, height], {"brand": brand, "orientation": "end_on",
                                                                   "occlusion": "none_visible"}


def xbat(sources):
    path = sources / "18022530/res_XBAT+_v1.0_RGB_test.zip"
    md5(path, "963ef245819b6b627d01d8ba92a550ed")
    with zipfile.ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            specimen = PurePosixPath(name).name.split("_")[0]
            if specimen in DEVICE_IDS and name.endswith(".jpg"):
                yield archive.read(name), name, specimen, None, {"visible_target": "device_exterior"}


def mixed_recyclables(sources):
    root = sources / "10972941"
    for index in range(125, 5000, 250):
        name = f"{index}.jpg"
        yield (root / name).read_bytes(), name, "conveyor_unresolved_session", None, {"visible_target": "unlabeled_clutter"}


def packaging_controls(sources):
    root = sources / "realwaste-cardboard"
    selected = (103, 113, 123, 133, 143, 153, 163, 173, 183, 193,
                202, 212, 222, 232, 242, 252, 262, 272, 282, 292)
    for index in selected:
        name = f"Cardboard_{index}.jpg"
        yield (root / name).read_bytes(), name, "realwaste_unresolved_capture_block", None, {"visible_target": "packaging"}


def prismatic(sources):
    path = sources / "RecyBat24-v3-originals.tar.gz"
    if sha256(path) != ARCHIVE_SHA256:
        raise ValueError("RecyBat24 archive checksum changed")
    seen = {"2"}  # A specimen-2 image was used in the earlier application demonstration.
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            if member.name.endswith("_pri.jpg"):
                specimen = PurePosixPath(member.name).stem.split("_")[0]
                if specimen not in seen:
                    seen.add(specimen)
                    yield archive.extractfile(member).read(), member.name, specimen, None, {"visible_target": "prismatic"}


def emit(output, cohort, source, environment, access, samples, index, manifest_hash):
    root = output / cohort
    (root / "annotations").mkdir(parents=True)
    (root / "test2017").mkdir()
    full, crops, digests = index
    files, images, annotations, exclusions = [], [], [], []
    cohort_groups = []
    for data, name, specimen, box, context in samples:
        digest = hashlib.sha256(data).hexdigest()
        with Image.open(BytesIO(data)) as image:
            image = ImageOps.exif_transpose(image)
            width, height = image.size
            sig = signature(image)
            target = signature(image.crop((box[0], box[1], box[0]+box[2], box[1]+box[3]))) if box else None
        if digest in digests or any(near(sig, other) for other in full) or (target and any(near(target, other) for other in crops)):
            exclusions.append({"source_file": name, "reason": "cross_cohort_duplicate_candidate"})
            continue
        matches = {group for other, group in cohort_groups if near(sig, other)}
        # Photographic lookalikes are excluded conservatively instead of treating them as independent.
        if matches or any(digest == row["sha256"] for row in files):
            exclusions.append({"source_file": name, "reason": "within_cohort_duplicate_candidate"})
            continue
        cohort_groups.append((sig, specimen))
        image_id = len(files) + 1
        filename = PurePosixPath(name).name
        (root / "test2017" / filename).write_bytes(data)
        images.append({"id": image_id, "file_name": filename, "width": width, "height": height})
        files.append({"file": filename, "source_file": name, "specimen": specimen, "environment": environment,
                      "scene": access, "sha256": digest, **context})
        if box:
            annotations.append({"id": image_id, "image_id": image_id, "category_id": 0, "bbox": box,
                                "area": box[2] * box[3], "iscrowd": 0})
    if not files:
        raise ValueError(f"No selected files from {cohort}")
    coco_path = root / "annotations/instances_test2017.json"
    write_json(coco_path, {"info": {"description": cohort}, "images": images, "annotations": annotations,
                          "categories": [{"id": i, "name": name} for i, name in enumerate(CLASSES)]})
    write_json(root / "manifest.json", {"cohort": cohort, "source": source, "license": "CC-BY-4.0",
                                      "screened_against_manifest_sha256": manifest_hash,
                                      "annotation_sha256": sha256(coco_path), "files": files, "exclusions": exclusions})
    print(cohort, len(files), len(annotations), "excluded", len(exclusions))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("development", type=Path)
    parser.add_argument("sources", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--only", choices=("cerbea_terminal", "xbat_closed_devices", "recybat_prismatic", "mixed_waste_unlabeled", "realwaste_packaging"))
    args = parser.parse_args()
    manifest = validate(args.development)
    index = development_index(args.development, manifest)
    digest = sha256(args.development / "MANIFEST.json")
    for cohort, source, environment, scene, samples in (
        ("cerbea_terminal", "https://zenodo.org/records/14878726", "CERBEA terminal bench", "single", cerbea),
        ("xbat_closed_devices", "https://zenodo.org/records/18022530", "XBAT+ device imaging", "single", xbat),
        ("recybat_prismatic", "https://zenodo.org/records/15232653", "RecyBat24 controlled capture", "single", prismatic),
        ("mixed_waste_unlabeled", "https://zenodo.org/records/10972941", "FORTH RECLAIM conveyor", "mixed", mixed_recyclables),
        ("realwaste_packaging", "https://doi.org/10.24432/C5SS4G", "RealWaste landfill tabletop", "single", packaging_controls),
    ):
        if args.only is None or cohort == args.only:
            emit(args.output, cohort, source, environment, scene, samples(args.sources), index, digest)
