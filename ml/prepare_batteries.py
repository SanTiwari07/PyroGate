"""Prepare an experimental, specimen-separated COCO dataset from RecyBat24 v3."""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import random
import tarfile
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from audit_recybat24 import ARCHIVE_SHA256


CLASSES = ("li_ion_cell", "pouch_battery")
SOURCE_CLASSES = {"cyl": 0, "po": 1}
SEED = 42


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


@dataclass
class Sample:
    source: str
    specimen: str
    category: int
    image: dict
    boxes: list
    digest: str = ""


def select(archive, entries):
    samples = {}
    excluded = {}
    for name, entry in entries.items():
        if not name.endswith("/annotations.json"):
            continue
        dataset = json.load(archive.extractfile(entry))
        boxes = defaultdict(list)
        for box in dataset["annotations"]:
            boxes[box["image_id"]].append(box)
        for image in dataset["images"]:
            source = str(PurePosixPath(name).with_name(image["file_name"]))
            specimen, *_, source_class = Path(image["file_name"]).stem.split("_")
            category = SOURCE_CLASSES.get(source_class)
            labels = boxes[image["id"]]
            if category is None:
                excluded[source] = "PRISMATIC_OUT_OF_SCOPE"
            elif not labels:
                excluded[source] = "VISIBLE_OBJECT_WITHOUT_ANNOTATION"
            elif any(box["category_id"] != category for box in labels):
                excluded[source] = "SPECIMEN_LABEL_MISMATCH"
            else:
                samples[source] = Sample(source, f"{source_class}-{specimen}", category, image, labels)
    return samples, excluded


def signatures(data_by_source, samples):
    crops = []
    for sample in samples:
        data = data_by_source[sample.source]
        sample.digest = hashlib.sha256(data).hexdigest()
        xywh = np.asarray([label["bbox"] for label in sample.boxes])
        left, top = np.floor(xywh[:, :2].min(axis=0)).astype(int)
        right, bottom = np.ceil((xywh[:, :2] + xywh[:, 2:]).max(axis=0)).astype(int)
        with Image.open(BytesIO(data)) as image:
            crop = image.crop((left, top, right, bottom)).convert("L")
            small = np.asarray(crop.resize((9, 8), Image.Resampling.LANCZOS))
            bits = np.packbits(small[:, :-1] > small[:, 1:]).tobytes()
            pixels = np.asarray(crop.resize((24, 24), Image.Resampling.LANCZOS), dtype=np.int16)
        crops.append((int.from_bytes(bits), pixels))
    return crops


def assign(samples, crops):
    parents = {sample.specimen: sample.specimen for sample in samples}

    def root(specimen):
        while parents[specimen] != specimen:
            specimen = parents[specimen]
        return specimen

    duplicate_links = []
    for index, sample in enumerate(samples):
        dhash, pixels = crops[index]
        for other_index in range(index):
            other = samples[other_index]
            if root(sample.specimen) == root(other.specimen):
                continue
            other_hash, other_pixels = crops[other_index]
            exact = sample.digest == other.digest
            near = (dhash ^ other_hash).bit_count() <= 3 and np.abs(pixels - other_pixels).mean() <= 2
            if exact or near:
                parents[root(other.specimen)] = root(sample.specimen)
                duplicate_links.append([sample.source, other.source, "sha256" if exact else "object_crop"])

    components = defaultdict(set)
    for specimen in parents:
        components[root(specimen)].add(specimen)
    classes = defaultdict(list)
    for specimens in components.values():
        labels = {specimen.split("-")[0] for specimen in specimens}
        if len(labels) != 1:
            raise ValueError(f"Inspect cross-class duplicate candidates: {sorted(specimens)}")
        classes[labels.pop()].append(sorted(specimens))

    rng = random.Random(SEED)
    assignments = {}
    for category, groups in sorted(classes.items()):
        groups.sort()
        rng.shuffle(groups)
        holdout = max(1, round(len(groups) * 0.15))
        for index, group in enumerate(groups):
            split = "test" if index < holdout else "val" if index < holdout * 2 else "train"
            assignments.update(dict.fromkeys(group, split))
    return assignments, duplicate_links


def emit(data_by_source, samples, assignments, output):
    stats = {}
    annotations_dir = output / "annotations"
    annotations_dir.mkdir()
    for split in ("train", "val", "test"):
        (output / f"{split}2017").mkdir()
        selected = [s for s in samples if assignments[s.specimen] == split]
        images, boxes, records = [], [], []
        for image_id, sample in enumerate(selected, 1):
            filename = f"{image_id:06d}_{sample.image['file_name']}"
            data = data_by_source[sample.source]
            (output / f"{split}2017" / filename).write_bytes(data)
            images.append({**sample.image, "id": image_id, "file_name": filename})
            records.append({"source": sample.source, "file": filename, "sha256": sample.digest,
                            "specimen": sample.specimen, "class": CLASSES[sample.category]})
            for box in sample.boxes:
                boxes.append({**box, "image_id": image_id, "id": len(boxes) + 1})
        coco = annotations_dir / f"instances_{split}2017.json"
        write_json(coco, {"info": {"description": "RecyBat24 v3 experimental subset"}, "images": images,
                          "annotations": boxes, "categories": [{"id": i, "name": c} for i, c in enumerate(CLASSES)]})
        stats[split] = {"images": len(images), "specimens": len({s.specimen for s in selected}),
                        "boxes_by_class": dict(Counter(CLASSES[b["category_id"]] for b in boxes)),
                        "annotation_sha256": sha256(coco), "files": records}
    return stats


def validate(output, splits=("train", "val", "test")):
    manifest = json.loads((output / "MANIFEST.json").read_text(encoding="utf-8"))
    specimens, hashes = {}, {}
    for split in splits:
        info = manifest["splits"][split]
        annotations = output / "annotations" / f"instances_{split}2017.json"
        coco = json.loads(annotations.read_text(encoding="utf-8"))
        if sha256(annotations) != info["annotation_sha256"] or len(coco["images"]) != info["images"]:
            raise ValueError(f"Annotation integrity failure in {split}")
        if tuple(c["name"] for c in coco["categories"]) != CLASSES:
            raise ValueError(f"Unexpected class mapping in {split}")
        if set(info["boxes_by_class"]) != set(CLASSES):
            raise ValueError(f"Class missing in {split}")
        if {i["file_name"] for i in coco["images"]} != {f["file"] for f in info["files"]}:
            raise ValueError(f"Image coverage mismatch in {split}")
        for file in info["files"]:
            digest = sha256(output / f"{split}2017" / file["file"])
            if (digest != file["sha256"] or hashes.setdefault(digest, split) != split
                    or specimens.setdefault(file["specimen"], split) != split
                    or manifest["specimen_assignments"][file["specimen"]] != split):
                raise ValueError(f"Image integrity or split leakage in {file['file']}")
    return manifest


def prepare(source, output):
    if output.exists():
        raise FileExistsError(f"Choose an unused output directory: {output}")
    if sha256(source) != ARCHIVE_SHA256:
        raise ValueError("Expected the verified RecyBat24 v3 originals archive")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary, tarfile.open(source, "r:gz") as archive:
        stage = Path(temporary)
        entries = {m.name: m for m in archive.getmembers() if m.isfile()}
        selected, exclusions = select(archive, entries)
        samples = sorted(selected.values(), key=lambda sample: (sample.specimen, sample.source))
        data_by_source = {
            entry.name: archive.extractfile(entry).read()
            for entry in entries.values() if entry.name in selected
        }
        assignments, links = assign(samples, signatures(data_by_source, samples))
        seen = set()
        unique = []
        for sample in samples:
            if sample.digest in seen:
                exclusions[sample.source] = "EXACT_DUPLICATE"
            else:
                unique.append(sample)
                seen.add(sample.digest)
        stats = emit(data_by_source, unique, assignments, stage)
        write_json(stage / "MANIFEST.json", {
            "schema_version": 1, "seed": SEED, "source": "https://zenodo.org/records/15232653",
            "source_sha256": ARCHIVE_SHA256, "license": "CC-BY-4.0",
            "creators": ["Ximena Carolina Acaro Chacón", "Fabrizio Lo Scudo", "Gregorio Cappuccino", "Carmine Dodaro"],
            "changes": "Selected cylindrical/pouch specimens, renamed images and regrouped COCO labels.",
            "splits": stats, "specimen_assignments": assignments, "duplicate_links": links,
            "exclusions": exclusions,
        })
        manifest = validate(stage)
        stage.rename(output)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archive", type=Path, help="Prepare new data. Omit to verify existing output.")
    args = parser.parse_args()
    manifest = prepare(args.archive, args.output) if args.archive else validate(args.output)
    for split, stats in manifest["splits"].items():
        print(split, stats["images"], "images,", stats["specimens"], "specimens,", stats["boxes_by_class"])
    print("Exclusions:", dict(Counter(manifest["exclusions"].values())))
    print("Cross-specimen duplicate links:", len(manifest["duplicate_links"]))


if __name__ == "__main__":
    main()
