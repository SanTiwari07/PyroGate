"""Create a derived multi-scale, mixed-object training split strictly from seven-class train2017."""

import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import random
import shutil

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from prepare_batteries import SEED, sha256, write_json
from prepare_seven_class import CLASSES


BG_PALETTES = (
    (118, 122, 126),
    (168, 162, 154),
    (92, 86, 78),
    (184, 146, 108),
    (210, 212, 214),
    (74, 82, 92),
)


def link_or_copy(src: Path, dst: Path):
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def make_background(rng: random.Random, negatives: list[Path], size: int = 640) -> np.ndarray:
    if negatives and rng.random() < 0.65:
        path = rng.choice(negatives)
        with Image.open(path) as im:
            im = im.convert("RGB")
            w, h = im.size
            if rng.random() < 0.5 and min(w, h) >= 320:
                crop_s = rng.randint(240, min(w, h))
                x0 = rng.randint(0, max(0, w - crop_s))
                y0 = rng.randint(0, max(0, h - crop_s))
                im = im.crop((x0, y0, x0 + crop_s, y0 + crop_s))
            im = im.resize((size, size), Image.Resampling.BILINEAR)
            if rng.random() < 0.5:
                im = ImageEnhance.Brightness(im).enhance(rng.uniform(0.8, 1.2))
            return np.array(im, dtype=np.uint8, copy=True)
    base = np.asarray(rng.choice(BG_PALETTES), dtype=np.float32)
    noise = np.random.default_rng(rng.randrange(1 << 30)).normal(0.0, 9.0, (size, size, 3))
    grad_x = np.linspace(-12, 12, size, dtype=np.float32)[None, :, None]
    grad_y = np.linspace(-10, 10, size, dtype=np.float32)[:, None, None]
    canvas = np.clip(base[None, None, :] + grad_x + grad_y + noise, 0, 255).astype(np.uint8)
    return canvas


def clip_iou(box: tuple[int, int, int, int], existing: list[tuple[int, int, int, int]]) -> float:
    x1, y1, x2, y2 = box
    area_a = max(1, (x2 - x1) * (y2 - y1))
    best = 0.0
    for ex1, ey1, ex2, ey2 in existing:
        ox1, oy1 = max(x1, ex1), max(y1, ey1)
        ox2, oy2 = min(x2, ex2), min(y2, ey2)
        inter = max(0, ox2 - ox1) * max(0, oy2 - oy1)
        area_b = max(1, (ex2 - ex1) * (ey2 - ey1))
        best = max(best, inter / (area_a + area_b - inter))
    return best


def paste_crop(canvas: np.ndarray, crop: np.ndarray, x: int, y: int, rng: random.Random) -> np.ndarray:
    ch, cw = crop.shape[:2]
    # Feathered edge alpha prevents sharp artificial crop borders
    alpha = np.ones((ch, cw), dtype=np.float32)
    feather = max(2, min(6, min(ch, cw) // 10))
    ramp = np.linspace(0.25, 1.0, feather, dtype=np.float32)
    alpha[:feather, :] *= ramp[:, None]
    alpha[-feather:, :] *= ramp[::-1, None]
    alpha[:, :feather] *= ramp[None, :]
    alpha[:, -feather:] *= ramp[None, ::-1]
    alpha_3 = alpha[:, :, None]

    # Mild brightness/contrast jitter on foreground crop
    gain = rng.uniform(0.88, 1.12)
    bias = rng.uniform(-10.0, 10.0)
    fg = np.clip(crop.astype(np.float32) * gain + bias, 0, 255)
    roi = canvas[y : y + ch, x : x + cw].astype(np.float32)
    canvas[y : y + ch, x : x + cw] = np.clip(fg * alpha_3 + roi * (1.0 - alpha_3), 0, 255).astype(np.uint8)
    return canvas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(".tools/datasets/seven-class-v1"))
    parser.add_argument("--output", type=Path, default=Path(".tools/datasets/seven-class-train-mix"))
    parser.add_argument("--count", type=int, default=1200)
    args = parser.parse_args()

    src_manifest = json.loads((args.source / "MANIFEST.json").read_text(encoding="utf-8"))
    if src_manifest["classes"] != list(CLASSES):
        raise ValueError("Source dataset does not match canonical seven classes")

    train_coco = json.loads((args.source / "annotations/instances_train2017.json").read_text(encoding="utf-8"))
    imgs_by_id = {im["id"]: im for im in train_coco["images"]}
    anns_by_img = defaultdict(list)
    for ann in train_coco["annotations"]:
        anns_by_img[ann["image_id"]].append(ann)

    # Strict train2017-only crop pool & empty-scene negatives
    crops_by_cls = defaultdict(list)
    neg_paths = []
    for iid, im in imgs_by_id.items():
        fpath = args.source / "train2017" / im["file_name"]
        boxes = anns_by_img[iid]
        if not boxes:
            neg_paths.append(fpath)
            continue
        if len(boxes) > 3:
            continue
        with Image.open(fpath) as pil:
            rgb = np.asarray(pil.convert("RGB"))
            h, w = rgb.shape[:2]
            for b in boxes:
                bx, by, bw, bh = b["bbox"]
                x1, y1 = max(0, int(round(bx))), max(0, int(round(by)))
                x2, y2 = min(w, int(round(bx + bw))), min(h, int(round(by + bh)))
                if x2 - x1 >= 24 and y2 - y1 >= 24:
                    crops_by_cls[b["category_id"]].append(rgb[y1:y2, x1:x2].copy())

    for cid, name in enumerate(CLASSES):
        if not crops_by_cls[cid]:
            raise ValueError(f"Missing train2017 crops for class {name}")
    print("Train crop pool counts:", {CLASSES[k]: len(v) for k, v in sorted(crops_by_cls.items())}, "neg:", len(neg_paths))

    if args.output.exists():
        shutil.rmtree(args.output)
    for sub in ("train2017", "val2017", "test2017", "annotations"):
        (args.output / sub).mkdir(parents=True, exist_ok=True)

    # Link/copy original splits intact
    for sp in ("train", "val", "test"):
        for src_f in (args.source / f"{sp}2017").iterdir():
            link_or_copy(src_f, args.output / f"{sp}2017" / src_f.name)
        shutil.copyfile(args.source / f"annotations/instances_{sp}2017.json",
                        args.output / f"annotations/instances_{sp}2017.json")

    rng = random.Random(SEED + 7)
    # Scene templates heavily balance minority hazards & safety confusers (cell vs can, pouch vs paper, etc.)
    templates = (
        [("vape_device",), ("vape_device", "pet_bottle"), ("vape_device", "metal_can")] * 3
        + [("powerbank",), ("powerbank", "paper_cardboard"), ("powerbank", "metal_can")] * 3
        + [("li_ion_cell",), ("li_ion_cell", "metal_can"), ("li_ion_cell", "li_ion_cell", "pet_bottle")] * 3
        + [("pouch_battery", "paper_cardboard"), ("pouch_battery", "metal_can")] * 2
        + [("metal_can",), ("metal_can", "pet_bottle"), ("metal_can", "paper_cardboard"), ("pet_bottle", "paper_cardboard")] * 2
        + [("vape_device", "powerbank", "paper_cardboard"), ("li_ion_cell", "pouch_battery", "metal_can")]
    )
    name_to_id = {name: i for i, name in enumerate(CLASSES)}

    new_images = list(train_coco["images"])
    new_anns = list(train_coco["annotations"])
    next_img_id = max(im["id"] for im in new_images) + 1
    next_ann_id = max(a["id"] for a in new_anns) + 1
    mix_counts = Counter()

    size = 640
    for idx in range(1, args.count + 1):
        canvas = make_background(rng, neg_paths, size=size)
        recipe = rng.choice(templates)
        placed = []
        placed_anns = []
        for cls_name in recipe:
            cid = name_to_id[cls_name]
            crop = rng.choice(crops_by_cls[cid])
            ch, cw = crop.shape[:2]
            if rng.random() < 0.5:
                crop = np.ascontiguousarray(crop[:, ::-1])
            if rng.random() < 0.45:
                k_rot = rng.choice((1, 2, 3))
                crop = np.ascontiguousarray(np.rot90(crop, k_rot))
                ch, cw = crop.shape[:2]
            # Target scale spans realistic 12%..48% of 640px frame depending on class
            max_span = rng.uniform(0.14, 0.46) * size
            if cls_name == "powerbank":
                max_span = rng.uniform(0.18, 0.52) * size
            elif cls_name == "li_ion_cell":
                max_span = rng.uniform(0.10, 0.34) * size
            scale = max_span / max(cw, ch)
            nw, nh = max(20, int(round(cw * scale))), max(20, int(round(ch * scale)))
            if nw >= size - 24 or nh >= size - 24:
                continue
            resized = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
            for _ in range(12):
                px = rng.randint(10, size - nw - 10)
                py = rng.randint(10, size - nh - 10)
                box = (px, py, px + nw, py + nh)
                if clip_iou(box, placed) < 0.08:
                    canvas = paste_crop(canvas, resized, px, py, rng)
                    placed.append(box)
                    placed_anns.append((cid, [float(px), float(py), float(nw), float(nh)]))
                    mix_counts[cls_name] += 1
                    break

        if not placed_anns:
            continue
        pil_out = Image.fromarray(canvas)
        if rng.random() < 0.12:
            pil_out = pil_out.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.4, 1.0)))
        fname = f"mix_{idx:05d}.jpg"
        pil_out.save(args.output / "train2017" / fname, "JPEG", quality=92)
        new_images.append({"id": next_img_id, "file_name": fname, "width": size, "height": size})
        for cid, bbox in placed_anns:
            new_anns.append({
                "id": next_ann_id,
                "image_id": next_img_id,
                "category_id": cid,
                "bbox": bbox,
                "area": bbox[2] * bbox[3],
                "iscrowd": 0,
            })
            next_ann_id += 1
        next_img_id += 1

    train_json_path = args.output / "annotations/instances_train2017.json"
    write_json(train_json_path, {
        "images": new_images,
        "annotations": new_anns,
        "categories": train_coco["categories"],
    })
    write_json(args.output / "MANIFEST.json", {
        "schema_version": 1,
        "seed": SEED,
        "classes": list(CLASSES),
        "base_dataset": str(args.source),
        "base_manifest_sha256": sha256(args.source / "MANIFEST.json"),
        "splits": {
            "train": {
                "images": len(new_images),
                "boxes": len(new_anns),
                "synthetic_mixed_images": len(new_images) - len(train_coco["images"]),
                "synthetic_mixed_boxes": dict(sorted(mix_counts.items())),
                "annotation_sha256": sha256(train_json_path),
            },
            "val": src_manifest["splits"]["val"],
            "test": src_manifest["splits"]["test"],
        },
    })
    print("Generated train-mix:", len(new_images), "train images,", len(new_anns), "boxes; mixed added:", dict(sorted(mix_counts.items())))


if __name__ == "__main__":
    main()
