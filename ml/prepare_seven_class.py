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
EVIDENCE = Path(__file__).parent / "evidence"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def source_items(path, reserved_hashes, reserved_groups, reserved_signatures, labels=CLASSES, *, exclusions=None):
    source = read(path)
    required = ("source_id", "record_url", "license", "attribution", "provenance", "redistribution_terms")
    if any(not isinstance(source.get(field), str) or not source[field].strip() for field in required):
        raise ValueError(f"Incomplete source rights and provenance: {path}")
    purposes = {"training_pool", "review_candidate"} if exclusions is not None else {"training_pool"}
    if source.get("training_permission_verified") is not True or source.get("purpose") not in purposes:
        raise ValueError(f"Source is outside the reviewed training pool: {path}")
    base = path.parent
    annotations = base / source["annotations"]
    if sha256(annotations) != source["annotation_sha256"]:
        raise ValueError(f"Unfrozen annotation file: {annotations}")
    coco = read(annotations)
    categories = {c["id"]: c["name"] for c in coco["categories"]}
    mapped = {raw: labels.index(canonical) for raw, canonical in source["class_map"].items()}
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
        annotations = boxes[image_id]
        negative = record.get("negative_verified") is True
        scopes = {"canonical_empty"} if labels == CLASSES else {"canonical_empty", "battery_free"}
        if negative and (annotations or record.get("negative_scope") not in scopes):
            raise ValueError(f"Negative scope does not match the selected profile or contains boxes: {name}")
        if (not isinstance(specimens, list) or (not specimens and not negative)
                or not all(isinstance(v, str) and v.strip() for v in [*specimens, session])
                or record.get("rights_verified") is not True or record.get("boxes_verified") is not True
                or (not annotations and not negative)):
            raise ValueError(f"Complete rights, annotation review and grouping are required: {name}")
        groups = {f"specimen:{v}" for v in specimens} | {f"session:{session}"}
        file = base / source["image_dir"] / name
        digest = sha256(file)
        if digest != record["sha256"]:
            raise ValueError(f"Unverified bytes: {name}")
        if digest in reserved_hashes or groups & reserved_groups:
            reason = "reserved evaluation specimen/session or exact bytes"
            if exclusions is None:
                raise ValueError(f"{reason}: {name}")
            exclusions.append({"source_id": source["source_id"], "file": name, "reason": reason})
            continue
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
            reason = "possible duplicate of a reserved evaluation image"
            if exclusions is None:
                raise ValueError(f"{reason}: {name}")
            exclusions.append({"source_id": source["source_id"], "file": name, "reason": reason})
            continue
        yield {"name": name, "file": file, "record": image, "boxes": boxes[image_id], "sha256": digest,
               "groups": groups, "specimens": specimens, "session": session, "fingerprints": fingerprints,
               "negative": negative, "negative_scope": record.get("negative_scope"),
               "environment": record.get("environment", "unspecified"),
               "orientation": record.get("orientation", "unspecified"),
               "image_kind": record.get("image_kind", "unspecified"),
               "scene_kind": record.get("scene_kind", "unspecified"),
               "negative_kind": record.get("negative_kind"),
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


def assign(items, groups, labels=CLASSES):
    has_negatives = any(item.get("negative") for item in items)
    counts = np.zeros((len(groups), len(labels) + has_negatives), dtype=int)
    for i, group in enumerate(groups):
        for item in group:
            if items[item].get("negative"):
                counts[i, -1] += 1
            for label, _ in items[item]["boxes"]:
                counts[i, label] += 1
    if np.any((counts[:, :len(labels)] > 0).sum(axis=0) < 3):
        raise ValueError("Each canonical class in the profile needs at least three independent specimen/session groups")
    if has_negatives and (counts[:, -1] > 0).sum() < 3:
        raise ValueError("Verified negatives require at least three independent groups for train, validation and test")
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


def emit(stage, items, assignments, links, reserve, labels=CLASSES):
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
                            "sha256": item["sha256"], "specimens": item["specimens"], "session": item["session"],
                            "negative": item.get("negative", False), "negative_scope": item.get("negative_scope")})
            for category, (x, y, w, h) in item["boxes"]:
                boxes.append({"id": len(boxes) + 1, "image_id": image_id, "category_id": category,
                              "bbox": [x, y, w, h], "area": w*h, "iscrowd": 0})
        path = stage / "annotations" / f"instances_{split}2017.json"
        write_json(path, {"info": {}, "images": images, "annotations": boxes,
                          "categories": [{"id": i, "name": name} for i, name in enumerate(labels)]})
        split_reports[split] = {"files": records, "images": len(images),
                                "specimens": len({s for r in records for s in r["specimens"]}),
                                "boxes": dict(Counter(labels[b["category_id"]] for b in boxes)),
                                "negative_images": sum(r["negative"] for r in records),
                                "annotation_sha256": sha256(path)}
    write_json(stage / "MANIFEST.json", {
        "seed": SEED, "classes": labels, "sources": {item["source"]["source_id"]: item["source"] for item in items},
        "splits": split_reports, "reserved_manifests": [sha256(path) for path in reserve],
        "duplicate_links": [{"from": [items[i]["source"]["source_id"], items[i]["name"]],
                             "to": [items[j]["source"]["source_id"], items[j]["name"]], "kind": kind}
                            for i, j, kind in links],
    })


def require_e2_reservations(paths):
    lock = read(EVIDENCE / "e2-cohorts.lock.json")
    frozen = read(EVIDENCE / "e2-frozen.json")["sha256"][".tools/datasets/battery-v1/MANIFEST.json"]
    provided = {sha256(path) for path in paths}
    absent = [name for name, digest in {"historical_recybat24": frozen, **lock}.items() if digest not in provided]
    if absent:
        raise ValueError(f"Missing or modified frozen E2 reservations: {', '.join(absent)}")


def composition(items, groups, links, labels, reserve):
    kept = [items[i] for group in groups for i in group]
    classes = {name: {"images": 0, "boxes": 0, "specimens": set(), "areas": []} for name in labels}
    sources = {}
    for item in kept:
        source_id = item["source"]["source_id"]
        per_source = sources.setdefault(source_id, {"rights": item["source"], "images": 0, "boxes": 0,
                                                   "negative_images": 0, "specimens": set(), "sessions": set()})
        per_source["images"] += 1
        per_source["boxes"] += len(item["boxes"])
        per_source["negative_images"] += item["negative"]
        per_source["specimens"].update(item["specimens"])
        per_source["sessions"].add(item["session"])
        for label in {label for label, _ in item["boxes"]}:
            row = classes[labels[label]]
            row["images"] += 1
            row["specimens"].update(item["specimens"])
        for label, (_, _, width, height) in item["boxes"]:
            row = classes[labels[label]]
            row["boxes"] += 1
            row["areas"].append(width * height / (item["record"]["width"] * item["record"]["height"]))
    for row in classes.values():
        row["specimens"] = len(row["specimens"])
        areas = row.pop("areas")
        row["relative_box_area_p10_p50_p90"] = np.percentile(areas, [10, 50, 90]).tolist() if areas else None
    for row in sources.values():
        row["specimens"] = len(row["specimens"])
        row["sessions"] = sorted(row["sessions"])
    return {
        "classes": classes, "sources": sources, "images": len(kept),
        "boxes": sum(len(item["boxes"]) for item in kept),
        "specimens": len({s for item in kept for s in item["specimens"]}),
        "group_components": len(groups), "duplicate_links": dict(Counter(kind for _, _, kind in links)),
        "negative_images": sum(item["negative"] for item in kept),
        "objects_per_image": dict(Counter(len(item["boxes"]) for item in kept)),
        "orientation": dict(Counter(item["orientation"] for item in kept)),
        "image_kind": dict(Counter(item["image_kind"] for item in kept)),
        "scene_kind": dict(Counter(item["scene_kind"] for item in kept)),
        "negative_kind": dict(Counter(item["negative_kind"] for item in kept if item["negative_kind"])),
        "environments": dict(Counter(item["environment"] for item in kept)),
        "reserved_manifests": [sha256(path) for path in reserve],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("sources", type=Path, nargs="+")
    parser.add_argument("--reserve", type=Path, action="append", required=True, help="Frozen evaluation image roster")
    parser.add_argument("--profile", choices=("seven", "battery"), default="seven")
    parser.add_argument("--audit-only", action="store_true", help="Write a composition report without creating splits")
    parser.add_argument("--require-e2-reservations", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a fresh output directory")
    labels = CLASSES if args.profile == "seven" else CLASSES[:2]
    if args.require_e2_reservations:
        require_e2_reservations(args.reserve)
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
        if manifest.get("cohort") == "cerbea_terminal":
            files = [{**row, "specimens": [row["specimen"], f"cerbea:{row['specimen']}"]} for row in files]
        reserved.extend(files)
    hashes = {row["sha256"] for row in reserved}
    groups = {f"specimen:{s}" for row in reserved for s in row.get("specimens", [row["specimen"]] if "specimen" in row else [])}
    groups.update(f"session:{row['session']}" for row in reserved if "session" in row)
    items = []
    sources = set()
    exclusions = [] if args.audit_only else None
    for path in args.sources:
        source = list(source_items(path, hashes, groups, reserved_signatures, labels, exclusions=exclusions))
        if not source or source[0]["source"]["source_id"] in sources:
            parser.error(f"Empty source or duplicate source ID: {path}")
        sources.add(source[0]["source"]["source_id"])
        items.extend(source)
    grouped, links = components(items)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.audit_only:
        report = composition(items, grouped, links, labels, args.reserve)
        report["reservation_exclusions"] = exclusions
        report["input_manifests"] = {read(path)["source_id"]: sha256(path) for path in args.sources}
        write_json(args.output, report)
        print(f"Audited {sum(map(len, grouped))} images in {len(grouped)} groups")
        return
    assignments = assign(items, grouped, labels)
    with TemporaryDirectory(dir=args.output.parent) as work:
        stage = Path(work)
        emit(stage, items, assignments, links, args.reserve, labels)
        stage.rename(args.output)
    print({split: len(indices) for split, indices in assignments.items()})


if __name__ == "__main__":
    main()
