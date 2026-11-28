"""Audit train/validation annotations and rendering without reading holdout images."""

import argparse
from collections import Counter
import json
from pathlib import Path
import random

import cv2
import numpy as np
from PIL import Image, ImageOps
from yolox.data import COCODataset, TrainTransform
from yolox.data.data_augment import preproc

from battery_model import EXPERIMENTAL_CLASSES, INPUT_SIZE, prepare_rgb
from prepare_batteries import validate, write_json


def draw_panel(image, annotations, predictions, title):
    canvas = image.copy()
    for records, color in ((annotations, (36, 205, 100)), (predictions, (55, 90, 255))):
        for label, box, confidence in records:
            x1, y1, x2, y2 = [round(n) for n in box]
            cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)
            text = f"{label} {confidence:.2f}" if confidence is not None else label
            origin = (x1, max(20, y1 - 4))
            cv2.putText(canvas, text, origin, cv2.FONT_HERSHEY_SIMPLEX, .48, (0, 0, 0), 3)
            cv2.putText(canvas, text, origin, cv2.FONT_HERSHEY_SIMPLEX, .48, color, 1)
    canvas = cv2.resize(canvas, (320, 320))
    canvas = cv2.copyMakeBorder(canvas, 24, 0, 0, 0, cv2.BORDER_CONSTANT, value=(25, 25, 25))
    cv2.putText(canvas, title[:51], (6, 16), cv2.FONT_HERSHEY_SIMPLEX, .4, (255, 255, 255), 1)
    return canvas


def audit(data, output):
    manifest = validate(data, splits=("train", "val"))
    split_reports = {}
    panels = []
    highest_tensor_delta = 0
    for split in ("train", "val"):
        loader = COCODataset(data_dir=str(data), json_file=f"instances_{split}2017.json",
                            name=f"{split}2017", img_size=(INPUT_SIZE, INPUT_SIZE),
                            preproc=TrainTransform(hsv_prob=0, flip_prob=0))
        assert loader.class_ids == [0, 1] and loader._classes == EXPERIMENTAL_CLASSES
        counts, boxes_by_class, shapes = Counter(), Counter(), Counter()
        areas = []
        rng = random.Random(42)
        samples = set()
        for cls in EXPERIMENTAL_CLASSES:
            class_records = [row for row in manifest["splits"][split]["files"] if row["class"] == cls]
            samples.update(row["file"] for row in rng.sample(class_records, 3))
        for index, image_id in enumerate(loader.ids):
            record = loader.coco.imgs[image_id]
            bgr = cv2.imread(str(data / f"{split}2017" / record["file_name"]))
            if bgr is None or bgr.shape[:2] != (record["height"], record["width"]):
                raise ValueError(f"Invalid image {record['file_name']}")
            height, width = bgr.shape[:2]
            shapes[f"{width}x{height}"] += 1
            annotations = loader.coco.imgToAnns[image_id]
            counts[len(annotations)] += 1
            assert 0 < len(annotations) <= 20
            expected, visual = [], []
            _, ratio = prepare_rgb(bgr[:, :, ::-1])
            for a in annotations:
                x, y, w, h = a["bbox"]
                assert w > 1 and h > 1 and 0 <= x <= width - w and 0 <= y <= height - h
                label = EXPERIMENTAL_CLASSES[a["category_id"]]
                boxes_by_class[label] += 1
                expected.append([a["category_id"], (x + w / 2) * ratio, (y + h / 2) * ratio, w * ratio, h * ratio])
                visual.append((label, (x, y, x + w, y + h), None))
                areas.append(w * h / (width * height))
            if record["file_name"] in samples:
                tensor, targets, _, _ = loader[index]
                deployed, _ = prepare_rgb(bgr[:, :, ::-1])
                np.testing.assert_array_equal(tensor, deployed[0])
                np.testing.assert_allclose(targets[:len(expected)], expected, atol=1e-4, rtol=0)
                with Image.open(data / f"{split}2017" / record["file_name"]) as image:
                    api, _ = prepare_rgb(np.asarray(ImageOps.exif_transpose(image).convert("RGB")))
                highest_tensor_delta = max(highest_tensor_delta, float(np.abs(deployed - api).max()))
                panels.append(draw_panel(bgr, visual, [], f"{split} {record['file_name']}"))
        split_reports[split] = {
            "images": len(loader), "specimens": manifest["splits"][split]["specimens"],
            "boxes_by_class": dict(boxes_by_class), "objects_per_image": dict(counts),
            "dimensions": dict(shapes), "relative_box_area_p10_p50_p90": np.percentile(areas, [10, 50, 90]).tolist(),
        }
    # A rectangular nonuniform image independently exercises resizing, channels and padding.
    rectangular = np.random.default_rng(42).integers(0, 256, (117, 338, 3), dtype=np.uint8)
    upstream, ratio = preproc(rectangular, (INPUT_SIZE, INPUT_SIZE))
    deployed, deployed_scale = prepare_rgb(rectangular[:, :, ::-1])
    np.testing.assert_array_equal(upstream, deployed[0])
    assert ratio == deployed_scale and deployed.shape == (1, 3, 640, 640)
    height = int(117 * ratio)
    assert np.all(deployed[:, :, height:] == 114)
    cv2.imwrite(str(output / "ground-truth.jpg"), np.vstack([np.hstack(panels[i:i+3]) for i in range(0, 12, 3)]))
    report = {"splits": split_reports, "paired_transform_images": len(panels), "max_api_jpeg_tensor_delta": highest_tensor_delta}
    write_json(output / "dataset-audit.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    audit(args.dataset, args.output)
