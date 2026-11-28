"""Build a provenance-reviewed, grouped seven-class YOLOX COCO dataset."""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import random
import shutil
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from prepare_batteries import SEED, sha256, write_json
from prepare_external_e2 import near, signature


CLASSES = ("li_ion_cell", "pouch_battery", "vape_device", "powerbank", "pet_bottle", "metal_can", "paper_cardboard")
SPLITS = ("train", "val", "test")
FRACTIONS = (.70, .15, .15)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def source_items(path, reserved_hashes, reserved_groups, reserved_signatures):
    source = read(path)
    required = ("source_id", "record_url", "license", "attribution", "provenance", "redistribution_terms")
    if any(not isinstance(source.get(field), str) or not source[field].strip() for field in required):
        raise ValueError(f"Incomplete source rights and provenance: {path}")
    if source.get("training_permission_verified") is not True or source.get("purpose") != "training_pool":
        raise ValueError(f"Source is outside the reviewed training pool: {path}")
    base = path.parent
    annotations = base / source["annotations"]
    if sha256(annotations) != source["annotation_sha256"]:
        raise ValueError(f"Unfrozen annotation file: {annotations}")
    coco = read(annotations)
    categories = {c["id"]: c["name"] for c in coco["categories"]}
    mapped = {raw: CLASSES.index(canonical) for raw, canonical in source["class_map"].items()}
    if not set(mapped) <= set(categories.values()):
        raise ValueError("Source class map contains absent categories")
    images = {im["id"]: im for im in coco["images"]}
    filenames = {im["file_name"] for im in images.values()}
    if (len(filenames) != len(images) or len(images) != len(coco["images"])
            or filenames != set(source["images"])):
        raise ValueError("Source image roster is ambiguous or incomplete")

    boxes = defaultdict(list)
    for box in coco["annotations"]:
        image = images[box["image_id"]]
        category = mapped[categories[box["category_id"]]]
        x, y, width, height = box["bbox"]
        if (not all(math.isfinite(n) for n in (x, y, width, height))
                or min(x, y) < 0 or min(width, height) <= 0
                or x + width > image["width"] or y + height > image["height"]
                or box.get("iscrowd", 0)):
            raise ValueError(f"Invalid or crowd box in {image['file_name']}")
        boxes[box["image_id"]].append((category, [x, y, width, height]))

    for image_id, image in images.items():
        name = image["file_name"]
        if Path(name).name != name or name in ("", ".", ".."):
            raise ValueError(f"Expected a plain source image filename: {name}")
        record = source["images"][name]
        specimens = record["specimens"]
        session = record["session"]
        if (not isinstance(specimens, list) or not specimens
                or not all(isinstance(v, str) and v.strip() for v in [*specimens, session])
                or record.get("rights_verified") is not True
                or record.get("boxes_verified") is not True or not boxes[image_id]):
            raise ValueError(f"Complete rights, boxes, specimens and capture session are required: {name}")
        groups = {f"specimen:{v}" for v in specimens} | {f"session:{session}"}
        file = base / source["image_dir"] / name
        digest = sha256(file)
        if digest != record["sha256"] or digest in reserved_hashes or groups & reserved_groups:
            raise ValueError(f"Unverified bytes or reserved evaluation specimen/session: {name}")
        with Image.open(file) as pixels:
            # Source boxes refer to stored, already-oriented pixels.
            if pixels.getexif().get(274, 1) != 1 or pixels.size != (image["width"], image["height"]):
                raise ValueError(f"Source needs confirmed oriented dimensions: {name}")
            pixels.load()
            if getattr(pixels, "is_animated", False):
                raise ValueError(f"Animated image is unsupported: {name}")
            fingerprints = [signature(pixels)]
            for _, (x, y, width, height) in boxes[image_id]:
                fingerprints.append(signature(pixels.crop((x, y, x + width, y + height))))
        if any(near(a, b) for a in fingerprints for b in reserved_signatures):
            raise ValueError(f"Possible duplicate of a reserved evaluation image: {name}")
        yield {"name": name, "file": file, "record": image, "boxes": boxes[image_id], "sha256": digest,
               "groups": groups, "specimens": specimens, "session": session, "fingerprints": fingerprints,
               "source": {k: source[k] for k in required}}


def components(items):
    parents = list(range(len(items)))

    def root(index):
        while index != parents[index]:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    identities, digests = {}, {}
    links, excluded = [], set()
    for i, item in enumerate(items):
        for group in sorted(item["groups"]):
            parents[root(i)] = root(identities.setdefault(group, i))
        previous = digests.setdefault(item["sha256"], i)
        if previous != i:
            if sorted(items[previous]["boxes"]) != sorted(item["boxes"]):
                raise ValueError(f"Duplicate image with conflicting boxes: {item['name']}")
            parents[root(i)] = root(previous)
            excluded.add(i)
            links.append([previous, i, "exact"])
            continue
        for j in range(i):
            if j in excluded or root(i) == root(j):
                continue
            full_a, *a = item["fingerprints"]
            full_b, *b = items[j]["fingerprints"]
            if near(full_a, full_b) or any(near(left, right) for left in a for right in b):
                parents[root(i)] = root(j)
                links.append([j, i, "near"])
    groups = defaultdict(list)
    for i in range(len(items)):
        if i not in excluded:
            groups[root(i)].append(i)
    return list(groups.values()), links


def assign(items, groups):
    counts = np.zeros((len(groups), len(CLASSES)), dtype=int)
    for i, group in enumerate(groups):
        for item in group:
            for label, _ in items[item]["boxes"]:
                counts[i, label] += 1
    if np.any((counts > 0).sum(axis=0) < 3):
        raise ValueError("Each canonical class needs at least three independent specimen/session groups")
    totals = counts.sum(axis=0)
    desired = np.asarray(FRACTIONS)[:, None] * totals
    best_score, best = np.inf, None
    rng = random.Random(SEED)
    for _ in range(256):
        observed = np.zeros_like(desired)
        splits = [[] for _ in SPLITS]
        order = rng.sample(range(len(groups)), len(groups))
        for i in order:
            value = counts[i]
            # Choose the largest reduction of class-normalized deviation from the target distribution.
            delta = (((observed + value - desired) ** 2 - (observed - desired) ** 2) / (totals ** 2)).sum(axis=1)
            delta -= ((observed == 0) & (value > 0)).sum(axis=1)
            split = int(np.argmin(delta))
            observed[split] += value
            splits[split].extend(groups[i])
        score = (((observed - desired) / totals) ** 2).sum()
        if np.all(observed > 0) and score < best_score:
            best_score, best = score, splits
    if best is None:
        raise ValueError("Could not populate every class in each leakage-free split")
    return dict(zip(SPLITS, best, strict=True))


def emit(stage, items, assignments, links, reserve):
    split_reports = {}
    (stage / "annotations").mkdir()
    for split, indices in assignments.items():
        (stage / f"{split}2017").mkdir()
        images, boxes, records = [], [], []
        for image_id, index in enumerate(sorted(indices), 1):
            item = items[index]
            name = f"{image_id:07d}{item['file'].suffix.lower()}"
            shutil.copyfile(item["file"], stage / f"{split}2017" / name)
            images.append({**item["record"], "id": image_id, "file_name": name})
            records.append({"source": item["source"]["source_id"], "source_file": item["name"], "file": name,
                            "sha256": item["sha256"], "specimens": item["specimens"], "session": item["session"]})
            for category, (x, y, w, h) in item["boxes"]:
                boxes.append({"id": len(boxes) + 1, "image_id": image_id, "category_id": category,
                              "bbox": [x, y, w, h], "area": w*h, "iscrowd": 0})
        path = stage / "annotations" / f"instances_{split}2017.json"
        write_json(path, {"info": {}, "images": images, "annotations": boxes,
                          "categories": [{"id": i, "name": name} for i, name in enumerate(CLASSES)]})
        split_reports[split] = {"files": records, "images": len(images),
                                "specimens": len({s for r in records for s in r["specimens"]}),
                                "boxes": dict(Counter(CLASSES[b["category_id"]] for b in boxes)),
                                "annotation_sha256": sha256(path)}
    write_json(stage / "MANIFEST.json", {
        "seed": SEED, "classes": CLASSES, "sources": {item["source"]["source_id"]: item["source"] for item in items},
        "splits": split_reports, "reserved_manifests": [sha256(path) for path in reserve],
        "duplicate_links": [{"from": [items[i]["source"]["source_id"], items[i]["name"]],
                             "to": [items[j]["source"]["source_id"], items[j]["name"]], "kind": kind}
                            for i, j, kind in links],
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("sources", type=Path, nargs="+")
    parser.add_argument("--reserve", type=Path, action="append", required=True, help="Frozen evaluation image roster")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a fresh output directory")
    reserved = []
    reserved_signatures = []
    for path in args.reserve:
        manifest = read(path)
        files = manifest["splits"]["test"]["files"] if "splits" in manifest else manifest["files"]
        anno_path = path.parent / "annotations/instances_test2017.json"
        expected = manifest["splits"]["test"]["annotation_sha256"] if "splits" in manifest else manifest["annotation_sha256"]
        if sha256(anno_path) != expected:
            raise ValueError(f"Reserved set annotation checksum mismatch: {anno_path}")
        coco = read(anno_path)
        images = {row["file_name"]: row["id"] for row in coco["images"]}
        reserved_boxes = defaultdict(list)
        for box in coco["annotations"]:
            reserved_boxes[box["image_id"]].append(box["bbox"])
        for row in files:
            name = row["file"]
            file = path.parent / "test2017" / name
            if Path(name).name != name or sha256(file) != row["sha256"]:
                raise ValueError(f"Reserved image checksum mismatch: {file}")
            with Image.open(file) as source:
                reserved_signatures.append(signature(source))
                for x, y, w, h in reserved_boxes[images[name]]:
                    reserved_signatures.append(signature(source.crop((x, y, x + w, y + h))))
        reserved.extend(files)
    hashes = {row["sha256"] for row in reserved}
    groups = {f"specimen:{s}" for row in reserved for s in row.get("specimens", [row["specimen"]] if "specimen" in row else [])}
    groups.update(f"session:{row['session']}" for row in reserved if "session" in row)
    items = []
    sources = set()
    for path in args.sources:
        source = list(source_items(path, hashes, groups, reserved_signatures))
        if not source or source[0]["source"]["source_id"] in sources:
            parser.error(f"Empty source or duplicate source ID: {path}")
        sources.add(source[0]["source"]["source_id"])
        items.extend(source)
    grouped, links = components(items)
    assignments = assign(items, grouped)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as work:
        stage = Path(work)
        emit(stage, items, assignments, links, args.reserve)
        stage.rename(args.output)
    print({split: len(indices) for split, indices in assignments.items()})


if __name__ == "__main__":
    main()
