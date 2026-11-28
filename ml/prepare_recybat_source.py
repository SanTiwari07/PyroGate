"""Build a seven-class source manifest from RecyBat24 v3 train+val splits only."""

import argparse
import os
from pathlib import Path
import shutil

from prepare_batteries import sha256, write_json
from prepare_seven_class import read


def link_or_copy(src: Path, dst: Path):
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--battery-v1", type=Path, default=Path(".tools/datasets/battery-v1"))
    parser.add_argument("--output", type=Path, default=Path(".tools/datasets/reviewed-sources/recybat-trainval"))
    parser.add_argument("--exclude-audit", type=Path, action="append", default=[])
    args = parser.parse_args()

    excluded = set()
    for audit_path in args.exclude_audit:
        audit = read(audit_path)
        for row in audit.get("reservation_exclusions", []):
            if row.get("source_id") == "recybat24-v3-trainval":
                excluded.add(row["file"])

    manifest = read(args.battery_v1 / "MANIFEST.json")
    img_dir = args.output / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    images, annotations, records = [], [], {}
    categories = [{"id": 0, "name": "li_ion_cell"}, {"id": 1, "name": "pouch_battery"}]
    img_id = 0
    ann_id = 0

    for split in ("train", "val"):
        split_info = manifest["splits"][split]
        coco = read(args.battery_v1 / f"annotations/instances_{split}2017.json")
        coco_imgs = {im["file_name"]: im for im in coco["images"]}
        boxes_by_img = {}
        for box in coco["annotations"]:
            boxes_by_img.setdefault(box["image_id"], []).append(box)
        for row in split_info["files"]:
            src_name = row["file"]
            out_name = f"{split}_{src_name}"
            if out_name in excluded:
                continue
            src_file = args.battery_v1 / f"{split}2017" / src_name
            digest = sha256(src_file)
            if digest != row["sha256"]:
                raise ValueError(f"Checksum mismatch for {src_file}")
            dst_file = img_dir / out_name
            if not dst_file.exists():
                link_or_copy(src_file, dst_file)
            im_meta = coco_imgs[src_name]
            img_id += 1
            images.append({
                "id": img_id,
                "file_name": out_name,
                "width": im_meta["width"],
                "height": im_meta["height"],
            })
            for box in boxes_by_img.get(im_meta["id"], []):
                ann_id += 1
                annotations.append({
                    "id": ann_id,
                    "image_id": img_id,
                    "category_id": box["category_id"],
                    "bbox": box["bbox"],
                    "area": box["area"],
                    "iscrowd": 0,
                })
            spec = f"recybat:{row['specimen']}"
            records[out_name] = {
                "sha256": digest,
                "specimens": [spec],
                "session": f"recybat:lab:{row['specimen']}",
                "environment": "RecyBat24 controlled capture",
                "orientation": "varied",
                "image_kind": "real_battery",
                "scene_kind": "single_or_grouped_cells",
                "rights_verified": True,
                "boxes_verified": True,
            }

    coco_path = args.output / "coco.json"
    write_json(coco_path, {"images": images, "annotations": annotations, "categories": categories})
    write_json(args.output / "source.json", {
        "source_id": "recybat24-v3-trainval",
        "record_url": manifest["source"],
        "license": "CC-BY-4.0",
        "attribution": ", ".join(manifest["creators"]),
        "provenance": "RecyBat24 v3 original images from train+val splits only (test split strictly reserved).",
        "redistribution_terms": "CC BY 4.0; retain attribution and license link.",
        "training_permission_verified": True,
        "purpose": "training_pool",
        "image_dir": "images",
        "annotations": "coco.json",
        "annotation_sha256": sha256(coco_path),
        "class_map": {"li_ion_cell": "li_ion_cell", "pouch_battery": "pouch_battery"},
        "images": records,
    })
    print(f"Prepared RecyBat24 train+val: {len(images)} images, {len(annotations)} boxes")


if __name__ == "__main__":
    main()
