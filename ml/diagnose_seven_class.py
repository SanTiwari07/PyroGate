"""Analyze a seven-class checkpoint on validation without opening the test split."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

from audit_recovery_data import draw_panel
from battery_model import CANONICAL_CLASSES, evaluate, iou, make_experiment, match_predictions, native_predictor
from prepare_batteries import sha256, write_json
from train_seven_class import seven_class_summary, validate_seven_class

THRESHOLDS = (0.05, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.70)
FOCUS = ("vape_device", "powerbank", "li_ion_cell", "paper_cardboard")


def diagnose(data, predict, output):
    scenes, outcomes, confidences, examples = [], defaultdict(Counter), defaultdict(list), {}

    def observe(record, image, truth, detections):
        scenes.append((truth, detections))
        height, width = image.shape[:2]
        for category, box in truth:
            name = CANONICAL_CLASSES[category]
            if name not in FOCUS:
                continue
            same = [score for cls, score, pred in detections if cls == category and iou(box, pred) >= 0.5]
            other = [score for cls, score, pred in detections if cls != category and iou(box, pred) >= 0.5]
            score = max(same, default=0)
            confidences[name].append(score)
            if score >= 0.55:
                kind = "correct_overlap"
            elif max(other, default=0) >= 0.55:
                kind = "wrong_class"
            elif score > 0:
                kind = "low_confidence"
            elif any(iou(box, pred) > 0.10 for _, _, pred in detections):
                kind = "poor_localization"
            else:
                kind = "no_nearby_prediction"
            x1, y1, x2, y2 = box
            area = (x2 - x1) * (y2 - y1) / (width * height)
            outcomes[name][kind] += 1
            outcomes[name][f"{kind}_under_5pct_area"] += int(area < 0.05)
            key = name, kind
            if kind != "correct_overlap" and key not in examples:
                labels = [(CANONICAL_CLASSES[cls], rect, None) for cls, rect in truth]
                predictions = [(CANONICAL_CLASSES[cls], rect, score) for cls, score, rect in detections[:5]]
                examples[key] = draw_panel(image, labels, predictions, f"{name} / {kind}")

    result = evaluate(data, "val", predict, observe=observe, classes=CANONICAL_CLASSES)
    sweep = []
    for threshold in THRESHOLDS:
        counts = Counter()
        for truth, dets in scenes:
            counts.update(match_predictions(truth, [d for d in dets if d[1] >= threshold], class_aware=True))
        per_class = {}
        for label, name in enumerate(CANONICAL_CLASSES):
            tp, fp, fn = counts[label, label], counts["background", label], counts[label, "background"]
            per_class[name] = dict(tp=tp, fp=fp, fn=fn, precision=tp / (tp + fp) if tp + fp else None,
                                   recall=tp / (tp + fn) if tp + fn else None)
        sweep.append(dict(threshold=threshold, per_class=per_class,
                          **seven_class_summary({"confidence": threshold}, scenes)))

    write_json(output / "diagnostics.json", {"metrics": result, "threshold_sweep": sweep,
                                            "overlap_outcomes": outcomes})
    figure, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    for name in FOCUS:
        points = [row["per_class"][name] for row in sweep if row["per_class"][name]["precision"] is not None]
        axes[0].plot([p["recall"] for p in points], [p["precision"] for p in points], ".-", label=name)
        axes[1].hist(confidences[name], bins=np.linspace(0, 1, 11), histtype="step", label=name)
    axes[0].set(xlabel="Recall", ylabel="Precision", xlim=(0, 1), ylim=(0, 1))
    axes[1].set(xlabel="Best same-class box confidence at IoU ≥ 0.5", ylabel="Validation boxes")
    for axes_item in axes:
        axes_item.legend()
    figure.savefig(output / "validation-curves.png", dpi=150)
    plt.close(figure)
    for (name, kind), image in examples.items():
        cv2.imwrite(str(output / f"{name}-{kind}.jpg"), image)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    validate_seven_class(args.dataset, splits=("val",))
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    if (checkpoint["plan"]["manifest_sha256"] != sha256(args.dataset / "MANIFEST.json")
            or checkpoint["plan"]["classes"] != list(CANONICAL_CLASSES)):
        parser.error("Checkpoint and validation manifest do not match")
    args.output.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(2)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = make_experiment(CANONICAL_CLASSES).get_model().to(device)
    model.load_state_dict(checkpoint["model"], strict=True)
    diagnose(args.dataset, native_predictor(model, device), args.output)
