"""Prepare Hugging Face / DrinkingWaste PET bottle and aluminum can annotations."""

import argparse
from collections import defaultdict
import os
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageOps

from prepare_batteries import sha256, write_json


def link_or_copy(src: Path, dst: Path):
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def bg_signature(im: Image.Image) -> np.ndarray:
    arr = np.asarray(im.convert("RGB").resize((48, 48), Image.Resampling.BILINEAR), dtype=np.float32)
    border = np.concatenate([arr[:6].reshape(-1, 3), arr[-6:].reshape(-1, 3),
                             arr[:, :6].reshape(-1, 3), arr[:, -6:].reshape(-1, 3)], axis=0)
    hist, _ = np.histogramdd(border, bins=(4, 4, 4), range=((0, 256), (0, 256), (0, 256)))
    hist = hist.flatten()
    return hist / (np.linalg.norm(hist) + 1e-6)


def cluster_sessions(sigs: list[np.ndarray], threshold: float = 0.95) -> list[int]:
    """Greedy background-signature grouping without single-linkage chaining."""
    centers: list[np.ndarray] = []
    out: list[int] = []
    for sig in sigs:
        best_idx = -1
        best_sim = threshold
        for idx, center in enumerate(centers):
            sim = float(np.dot(sig, center))
            if sim >= best_sim:
                best_sim = sim
                best_idx = idx
        if best_idx < 0:
            centers.append(sig)
            out.append(len(centers))
        else:
            out.append(best_idx + 1)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path(".tools/datasets/hf-drinking-waste/data/dataset/train/VOCdevkit/VOC2021"))
    parser.add_argument("--output", type=Path, default=Path(".tools/datasets/reviewed-sources/drinking-waste-v1"))
    args = parser.parse_args()

    img_out = args.output / "images"
    img_out.mkdir(parents=True, exist_ok=True)
    categories = [{"id": 0, "name": "PET_BOTTLE"}, {"id": 1, "name": "ALU_CAN"}]
    cat_map = {"BOTTLE": 0, "ALU_CAN": 1}

    parsed = []
    sigs = []
    seen_sha = set()
    for xml_path in sorted((args.input / "Annotations").glob("*.xml")):
        root = ET.parse(xml_path).getroot()
        src_img = args.input / "JPEGImages" / f"{xml_path.stem}.jpg"
        if not src_img.exists():
            continue
        file_sha = sha256(src_img)
        if file_sha in seen_sha:
            continue
        with Image.open(src_img) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            w, h = im.size
            sig = bg_signature(im)
        boxes = []
        for obj in root.findall("object"):
            lbl = obj.findtext("name")
            if lbl not in cat_map:
                continue
            b = obj.find("bndbox")
            x1 = max(0.0, float(b.findtext("xmin")))
            y1 = max(0.0, float(b.findtext("ymin")))
            x2 = min(float(w), float(b.findtext("xmax")))
            y2 = min(float(h), float(b.findtext("ymax")))
            if x2 <= x1 or y2 <= y1:
                continue
            boxes.append((cat_map[lbl], [x1, y1, x2 - x1, y2 - y1]))
        if not boxes:
            continue
        seen_sha.add(file_sha)
        parsed.append((xml_path.stem, src_img, w, h, boxes))
        sigs.append(sig)

    clusters = cluster_sessions(sigs)
    images, annotations, records = [], [], {}
    ann_id = 0
    for idx, ((stem, src_img, w, h, boxes), cid) in enumerate(zip(parsed, clusters), 1):
        out_name = f"dw_{stem}.jpg"
        dst = img_out / out_name
        if not dst.exists():
            link_or_copy(src_img, dst)
        images.append({"id": idx, "file_name": out_name, "width": w, "height": h})
        for cat_id, bbox in boxes:
            ann_id += 1
            annotations.append({
                "id": ann_id,
                "image_id": idx,
                "category_id": cat_id,
                "bbox": bbox,
                "area": bbox[2] * bbox[3],
                "iscrowd": 0,
            })
        cls_tag = "pet" if boxes[0][0] == 0 else "can"
        sess = f"dw:bg-{cid:03d}:{cls_tag}"
        records[out_name] = {
            "sha256": sha256(dst),
            "specimens": [f"dw:item:{stem}"],
            "session": sess,
            "environment": "drinking-waste indoor/outdoor surfaces",
            "orientation": "varied",
            "image_kind": "ordinary_recyclable",
            "scene_kind": "single_object",
            "rights_verified": True,
            "boxes_verified": True,
        }

    coco_path = args.output / "coco.json"
    write_json(coco_path, {"images": images, "annotations": annotations, "categories": categories})
    write_json(args.output / "source.json", {
        "source_id": "drinking-waste-cc0-mit-v1",
        "record_url": "https://huggingface.co/datasets/introvoyz041/opencv_recyclablewaste_detection",
        "license": "CC0-1.0 (images) / MIT (annotations)",
        "attribution": "Arkadiy Serezhkin (Drinking Waste Classification, CC0-1.0); PDooDP / introvoyz041 (VOC2021 boxes, MIT)",
        "provenance": "DrinkingWaste CC0 images with MIT VOC2021 PET/AluCan annotations; visual contact-sheet verified and background-session grouped.",
        "redistribution_terms": "CC0 1.0 images and MIT annotations.",
        "training_permission_verified": True,
        "purpose": "training_pool",
        "image_dir": "images",
        "annotations": "coco.json",
        "annotation_sha256": sha256(coco_path),
        "class_map": {"PET_BOTTLE": "pet_bottle", "ALU_CAN": "metal_can"},
        "images": records,
    })
    print(f"Prepared DrinkingWaste: {len(images)} images, {len(annotations)} boxes, {len(set(clusters))} bg clusters")


if __name__ == "__main__":
    main()
