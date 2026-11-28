"""Audit the original-image archive from Zenodo record 15232653."""

import argparse
from collections import Counter, defaultdict
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path, PurePosixPath
import tarfile

from PIL import Image


ARCHIVE_SHA256 = "4a7c484564d96614f3a0e6a977276fa4f8715eae20c91c0c036b09cbbe5391ce"
CATEGORIES = {0: "cylindric", 1: "pouch", 2: "prismatic"}
SPECIMEN_CLASSES = {"cyl": "cylindric", "po": "pouch", "pri": "prismatic"}


def audit(path: Path) -> dict:
    with path.open("rb") as archive_file:
        digest = hashlib.file_digest(archive_file, "sha256").hexdigest()
    if digest != ARCHIVE_SHA256:
        raise ValueError("SHA-256 does not match the RecyBat24 v3 originals archive.")

    annotations = {}
    image_sizes = {}
    image_hashes = Counter()
    specimen_splits = defaultdict(set)
    perceptual_hashes = defaultdict(list)
    with tarfile.open(path, "r|gz") as archive:
        for entry in archive:
            if not entry.isfile():
                continue
            member = PurePosixPath(entry.name)
            split = member.parent.name
            if member.name == "annotations.json":
                annotations[split] = json.load(archive.extractfile(entry))
            elif member.suffix.lower() == ".jpg":
                data = archive.extractfile(entry).read()
                image_hashes[hashlib.sha256(data).hexdigest()] += 1
                filename_fields = member.stem.split("_")
                category = SPECIMEN_CLASSES[filename_fields[-1]]
                specimen_splits[category, filename_fields[0]].add(split)
                with Image.open(BytesIO(data)) as image:
                    image_sizes[split, member.name] = image.size
                    small = image.convert("L").resize((9, 8), Image.Resampling.LANCZOS)
                    pixels = small.get_flattened_data()
                # Compare each pixel with its right neighbor to compute a 64-bit dHash.
                bits = (
                    1 << (row * 8 + col)
                    for row in range(8)
                    for col in range(8)
                    if pixels[row * 9 + col] > pixels[row * 9 + col + 1]
                )
                perceptual_hashes[split].append(sum(bits))

    stats = {}
    for split, coco in sorted(annotations.items()):
        categories = {c["id"]: c["name"] for c in coco["categories"]}
        if categories != CATEGORIES:
            raise ValueError(f"Unexpected category mapping in {split}: {categories}")
        images = {image["id"]: image for image in coco["images"]}
        names = {image["file_name"] for image in images.values()}
        archive_names = {name for folder, name in image_sizes if folder == split}
        if len(images) != len(coco["images"]) or len(names) != len(images) or names != archive_names:
            raise ValueError(f"Image records do not correspond one-to-one with {split} JPEGs.")
        for image in images.values():
            if image_sizes[split, image["file_name"]] != (image["width"], image["height"]):
                raise ValueError(f"Image size mismatch in {split}: {image['file_name']}")

        boxes = Counter()
        labeled_images = set()
        for annotation in coco["annotations"]:
            image = images[annotation["image_id"]]
            x, y, width, height = annotation["bbox"]
            if (
                not all(map(math.isfinite, (x, y, width, height)))
                or min(x, y) < 0
                or min(width, height) <= 0
                or x + width > image["width"] + 1e-6
                or y + height > image["height"] + 1e-6
            ):
                raise ValueError(f"Invalid bounding box in {split}: {annotation['id']}")
            boxes[categories[annotation["category_id"]]] += 1
            labeled_images.add(annotation["image_id"])
        stats[split] = {
            "images": len(images),
            "boxes_by_class": dict(boxes),
            "images_without_boxes": sorted(images[image_id]["file_name"] for image_id in images.keys() - labeled_images),
        }

    return {
        "archive_sha256": digest,
        "upstream_splits": stats,
        "specimens_by_class": dict(Counter(category for category, _ in specimen_splits)),
        "specimens_crossing_upstream_splits": dict(
            Counter(category for (category, _), splits in specimen_splits.items() if len(splits) > 1)
        ),
        "exact_duplicate_files": sum(count - 1 for count in image_hashes.values()),
        "cross_split_dhash_pairs_with_distance_at_most_5": sum(
            (train_hash ^ val_hash).bit_count() <= 5
            for train_hash in perceptual_hashes["train"]
            for val_hash in perceptual_hashes["val"]
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    print(json.dumps(audit(parser.parse_args().archive), indent=2, sort_keys=True))
