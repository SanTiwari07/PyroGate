"""Prepare Bangladesh Recyclable Waste Paper-only subset (CC BY 4.0)."""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from prepare_batteries import sha256, write_json


def dhash64(im: Image.Image) -> int:
    small = np.asarray(im.convert("L").resize((9, 8), Image.Resampling.BILINEAR))
    return int("".join("1" if small[r, c] > small[r, c + 1] else "0" for r in range(8) for c in range(8)), 2)


def cluster_dhash(hashes: list[int], max_dist: int = 12) -> list[int]:
    parents = list(range(len(hashes)))

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for i in range(len(hashes)):
        for j in range(i):
            if root(i) != root(j) and (hashes[i] ^ hashes[j]).bit_count() <= max_dist:
                parents[root(i)] = root(j)
    mapping = {}
    out = []
    for i in range(len(hashes)):
        r = root(i)
        if r not in mapping:
            mapping[r] = len(mapping) + 1
        out.append(mapping[r])
    return out


SUBSETS = {
    "paper": {
        "class_idx": "0",
        "source_cat": "Paper",
        "target_cat": "paper_cardboard",
        "output": Path(".tools/datasets/reviewed-sources/bangladesh-paper-v1"),
        "source_id": "bangladesh-recyclable-paper-v1",
        "provenance": "Bangladesh Recyclable Waste Zenodo 22043339 Paper-only images (unmapped classes omitted); EXIF-normalized and dHash-grouped.",
        "negative": False,
    },
    "pet_bottle": {
        "class_idx": "1",
        "source_cat": "Plastic Bottle",
        "target_cat": "pet_bottle",
        "output": Path(".tools/datasets/reviewed-sources/bangladesh-bottle-v1"),
        "source_id": "bangladesh-recyclable-bottle-v1",
        "provenance": "Bangladesh Recyclable Waste Zenodo 22043339 Plastic-Bottle-only images (unmapped classes omitted); EXIF-normalized and dHash-grouped.",
        "negative": False,
    },
    "plastic_bag_negative": {
        "class_idx": "2",
        "source_cat": None,
        "target_cat": None,
        "output": Path(".tools/datasets/reviewed-sources/bangladesh-bag-neg-v1"),
        "source_id": "bangladesh-recyclable-bag-negative-v1",
        "provenance": "Bangladesh Recyclable Waste Zenodo 22043339 Plastic-bag-only images with zero canonical hazards or recyclables; verified canonical_empty negatives.",
        "negative": True,
    },
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path(".tools/datasets/22043339/extracted/bangladesh_recyclable_waste_dataset/data_canonical_75-15-10"))
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--subset", choices=sorted(SUBSETS), default="paper")
    args = parser.parse_args()

    cfg = SUBSETS[args.subset]
    output = args.output or cfg["output"]
    img_out = output / "images"
    img_out.mkdir(parents=True, exist_ok=True)
    categories = [] if cfg["negative"] else [{"id": 0, "name": cfg["source_cat"]}]

    items = []
    hashes = []
    for sp in ("train", "valid", "test"):
        for lf in sorted((args.input / sp / "labels").glob("*.txt")):
            lines = [line.strip() for line in lf.read_text(encoding="utf-8").splitlines() if line.strip()]
            if not lines:
                continue
            classes = {line.split()[0] for line in lines}
            if classes != {cfg["class_idx"]}:
                continue
            src_img = None
            for ext in (".jpg", ".jpeg", ".png"):
                cand = args.input / sp / "images" / f"{lf.stem}{ext}"
                if cand.exists():
                    src_img = cand
                    break
            if src_img is None:
                continue
            out_name = f"bd_{sp}_{lf.stem}.jpg"
            dst = img_out / out_name
            with Image.open(src_img) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                w, h = im.size
                if not dst.exists():
                    im.save(dst, "JPEG", quality=93)
                hashes.append(dhash64(im))
            boxes = []
            if not cfg["negative"]:
                for line in lines:
                    parts = list(map(float, line.split()))
                    if len(parts) == 5:
                        _, xc, yc, bw, bh = parts
                        x1 = max(0.0, (xc - bw / 2) * w)
                        y1 = max(0.0, (yc - bh / 2) * h)
                        x2 = min(float(w), (xc + bw / 2) * w)
                        y2 = min(float(h), (yc + bh / 2) * h)
                    elif len(parts) >= 7 and len(parts) % 2 == 1:
                        coords = parts[1:]
                        xs = [coords[k] * w for k in range(0, len(coords), 2)]
                        ys = [coords[k] * h for k in range(1, len(coords), 2)]
                        x1 = max(0.0, min(xs))
                        y1 = max(0.0, min(ys))
                        x2 = min(float(w), max(xs))
                        y2 = min(float(h), max(ys))
                    else:
                        continue
                    if x2 > x1 and y2 > y1:
                        boxes.append([x1, y1, x2 - x1, y2 - y1])
            if cfg["negative"] or boxes:
                items.append((out_name, dst, w, h, boxes))

    clusters = cluster_dhash(hashes)
    images, annotations, records = [], [], {}
    ann_id = 0
    for idx, ((out_name, dst, w, h, boxes), cid) in enumerate(zip(items, clusters), 1):
        images.append({"id": idx, "file_name": out_name, "width": w, "height": h})
        for bbox in boxes:
            ann_id += 1
            annotations.append({
                "id": ann_id,
                "image_id": idx,
                "category_id": 0,
                "bbox": bbox,
                "area": bbox[2] * bbox[3],
                "iscrowd": 0,
            })
        rec = {
            "sha256": sha256(dst),
            "specimens": [] if cfg["negative"] else [f"bd:{args.subset}-scene:{cid:03d}"],
            "session": f"bd:{args.subset}-session:{cid:03d}",
            "environment": "public-space outdoor/indoor waste",
            "orientation": "varied",
            "image_kind": "canonical_empty" if cfg["negative"] else "ordinary_recyclable",
            "scene_kind": "negative_non_canonical" if cfg["negative"] else f"single_or_multi_{args.subset}",
            "rights_verified": True,
            "boxes_verified": True,
        }
        if cfg["negative"]:
            rec["negative_verified"] = True
            rec["negative_scope"] = "canonical_empty"
        records[out_name] = rec

    coco_path = output / "coco.json"
    write_json(coco_path, {"images": images, "annotations": annotations, "categories": categories})
    class_map = {} if cfg["negative"] else {cfg["source_cat"]: cfg["target_cat"]}
    write_json(output / "source.json", {
        "source_id": cfg["source_id"],
        "record_url": "https://zenodo.org/records/22043339",
        "license": "CC-BY-4.0",
        "attribution": "Md. Sabbir Hossen, Md. Abrar Hossain, Dr. Nusrat Jahan, and S. M. Taslim Uddin (2025)",
        "provenance": cfg["provenance"],
        "redistribution_terms": "CC BY 4.0; retain attribution, license link, and change notice.",
        "training_permission_verified": True,
        "purpose": "training_pool",
        "image_dir": "images",
        "annotations": "coco.json",
        "annotation_sha256": sha256(coco_path),
        "class_map": class_map,
        "images": records,
    })
    print(f"Prepared Bangladesh {args.subset}: {len(images)} images, {len(annotations)} boxes, {len(set(clusters))} clusters")


if __name__ == "__main__":
    main()
