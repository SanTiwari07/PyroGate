"""Shared experimental YOLOX-nano configuration and evaluation."""

from collections import Counter
from pathlib import Path
import sys
from time import perf_counter

import cv2
import numpy as np
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval
import torch
from yolox.exp import get_exp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.services.yolox import EXPERIMENTAL_CLASSES, INPUT_SIZE, decode, prepare_rgb


def make_experiment():
    exp = get_exp(exp_name="yolox-nano")
    exp.num_classes = len(EXPERIMENTAL_CLASSES)
    exp.input_size = exp.test_size = (INPUT_SIZE, INPUT_SIZE)
    return exp


def native_predictor(model, device):
    model.eval()

    @torch.inference_mode()
    def predict(tensor):
        return model(torch.from_numpy(tensor).to(device)).cpu().numpy()

    return predict


def iou(a, b):
    overlap = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return overlap / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - overlap)


def match_predictions(truth, predictions, class_aware=False):
    """Match each box once, highest-confidence prediction first, at IoU ≥ 0.5."""
    counts = Counter()
    remaining = dict(enumerate(truth))
    for category, _, box in sorted(predictions, key=lambda detection: -detection[1]):
        overlap, index = max(
            ((iou(box, target), index) for index, (label, target) in remaining.items()
             if not class_aware or label == category), default=(0.0, -1),
        )
        label = remaining.pop(index)[0] if overlap >= 0.5 else "background"
        counts[label, category] += 1
    for label, _ in remaining.values():
        counts[label, "background"] += 1
    return counts


def evaluate(data, split, predict, threshold=0.55, observe=None):
    coco = COCO(str(data / "annotations" / f"instances_{split}2017.json"))
    results, times = [], []
    confusion, class_matches = Counter(), Counter()
    for image_id, record in coco.imgs.items():
        bgr = cv2.imread(str(data / f"{split}2017" / record["file_name"]))
        if bgr is None:
            raise ValueError(f"Missing image: {record['file_name']}")
        height, width = bgr.shape[:2]
        start = perf_counter()
        tensor, ratio = prepare_rgb(bgr[:, :, ::-1])
        raw = predict(tensor)
        operating = decode(raw, len(EXPERIMENTAL_CLASSES), ratio, width, height, floor=0.25)
        times.append((perf_counter() - start) * 1000)
        detections = decode(raw, len(EXPERIMENTAL_CLASSES), ratio, width, height, floor=0.001)
        expected = []
        for annotation in coco.imgToAnns[image_id]:
            x, y, w, h = annotation["bbox"]
            expected.append((annotation["category_id"], (x, y, x + w, y + h)))
        if observe is not None:
            observe(record, bgr, expected, detections)
        for cls, score, (x1, y1, x2, y2) in detections:
            results.append({"image_id": image_id, "category_id": cls, "score": score,
                            "bbox": [x1, y1, x2 - x1, y2 - y1]})
        selected = [row for row in (operating if threshold >= 0.25 else detections) if row[1] >= threshold]
        confusion.update(match_predictions(expected, selected))
        class_matches.update(match_predictions(expected, selected, class_aware=True))

    ap50, ap = 0.0, 0.0
    if results:
        evaluator = COCOeval(coco, coco.loadRes(results), "bbox")
        evaluator.evaluate()
        evaluator.accumulate()
        evaluator.summarize()
        ap, ap50 = (float(v) for v in evaluator.stats[:2])
    per_class = {}
    n = len(EXPERIMENTAL_CLASSES)
    for cls, label in enumerate(EXPERIMENTAL_CLASSES):
        tp = class_matches[cls, cls]
        fp = class_matches["background", cls]
        fn = class_matches[cls, "background"]
        per_class[label] = {"precision": tp / (tp + fp) if tp + fp else None,
                            "recall": tp / (tp + fn) if tp + fn else None, "tp": tp, "fp": fp, "fn": fn}
    localized = sum(v for (t, p), v in confusion.items() if t != "background" and p != "background")
    positives = sum(len(items) for items in coco.imgToAnns.values())
    labels = (*EXPERIMENTAL_CLASSES, "background")
    ids = (*range(n), "background")
    return {
        "split": split, "images": len(coco.imgs), "confidence": threshold, "iou": 0.5,
        "map50": ap50, "map50_95": ap, "hazard_localization_recall": localized / positives,
        "per_class": per_class, "latency_p95_ms": float(np.percentile(times, 95)),
        "confusion_labels": labels, "confusion_matrix": [[confusion[t, p] for p in ids] for t in ids],
    }
