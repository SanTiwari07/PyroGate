"""Measure confidence and localization errors on validation or the E1 training sample."""

import argparse
from collections import Counter
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch

from audit_recovery_data import draw_panel
from battery_model import EXPERIMENTAL_CLASSES, evaluate, iou, make_experiment, match_predictions, native_predictor
from prepare_batteries import sha256, validate, write_json


THRESHOLDS = (0.05, 0.10, 0.20, 0.30, 0.40, 0.55)


def inspect(data, output, predict):
    confusion = {threshold: Counter() for threshold in THRESHOLDS}
    class_matches = {threshold: Counter() for threshold in THRESHOLDS}
    confidence = []
    best_iou = {0.05: [], 0.55: []}
    examples = {}
    for name in ("matched", "missed"):
        examples[name] = []

    def observe(record, image, truth, detections):
        confidence.append(detections[0][1] if detections else 0.0)
        for threshold in THRESHOLDS:
            selected = [row for row in detections if row[1] >= threshold]
            confusion[threshold].update(match_predictions(truth, selected))
            class_matches[threshold].update(match_predictions(truth, selected, class_aware=True))
            if threshold in best_iou:
                best_iou[threshold].extend(
                    max((iou(box, item[2]) for item in selected), default=0) for _, box in truth
                )
        operating = [row for row in detections if row[1] >= 0.55]
        correct = match_predictions(truth, operating, class_aware=True)
        kind = "matched" if any(correct[cls, cls] for cls in range(2)) else "missed"
        if len(examples[kind]) < 3:
            annotations = [(EXPERIMENTAL_CLASSES[cls], box, None) for cls, box in truth]
            candidates = operating or detections[:1]
            predicted = [(EXPERIMENTAL_CLASSES[cls], box, score) for cls, score, box in candidates[:5]]
            examples[kind].append(draw_panel(image, annotations, predicted, f"{kind} {record['file_name']}"))

    metrics = evaluate(data, "val", predict, observe=observe)
    sweep = []
    for threshold in THRESHOLDS:
        classes = class_matches[threshold]
        boxes = confusion[threshold]
        localized = sum(boxes[a, b] for a in range(2) for b in range(2))
        missing = sum(boxes[a, "background"] for a in range(2))
        false = sum(boxes["background", b] for b in range(2))
        per_class = {}
        for cls, name in enumerate(EXPERIMENTAL_CLASSES):
            tp, fp, fn = classes[cls, cls], classes["background", cls], classes[cls, "background"]
            per_class[name] = {"precision": tp / (tp + fp) if tp + fp else None,
                               "recall": tp / (tp + fn), "tp": tp, "fp": fp, "fn": fn}
        sweep.append({"threshold": threshold, "recall": localized / (localized + missing),
                      "precision": localized / (localized + false) if localized + false else None,
                      "localized": localized, "false_negatives": missing, "false_positives": false,
                      "class_mismatches": boxes[0, 1] + boxes[1, 0], "per_class": per_class})

    figure, axes = plt.subplots(1, 3, figsize=(12, 3.5), layout="constrained")
    for label in EXPERIMENTAL_CLASSES:
        curve = [point["per_class"][label] for point in sweep if point["per_class"][label]["precision"] is not None]
        axes[0].plot([point["recall"] for point in curve], [point["precision"] for point in curve], "o-", label=label)
    axes[0].set(xlabel="Recall", ylabel="Precision", xlim=(-.02, 1.02), ylim=(-.02, 1.02))
    axes[0].legend(fontsize=8)
    axes[1].hist(confidence, bins=np.linspace(0, 1, 21))
    axes[1].set(xlabel="Highest score per image", ylabel="Images")
    for threshold, values in best_iou.items():
        axes[2].hist(values, bins=np.linspace(0, 1, 21), histtype="step", label=f"score ≥ {threshold}")
    axes[2].set(xlabel="Best IoU per ground-truth box", ylabel="Boxes")
    axes[2].legend(fontsize=8)
    figure.savefig(output / "validation-curves.png", dpi=150)
    plt.close(figure)
    panels = examples["matched"] + examples["missed"]
    if panels:
        cv2.imwrite(str(output / "predictions.jpg"), np.hstack(panels))
    write_json(output / "validation-diagnostics.json", {
        "metrics": metrics, "threshold_sweep": sweep, "highest_score_p10_p50_p90": np.percentile(confidence, [10, 50, 90]).tolist(),
        "best_iou_p10_p50_p90": {k: np.percentile(v, [10, 50, 90]).tolist() for k, v in best_iou.items()},
    })
    print("AP50", metrics["map50"], "AP50–95", metrics["map50_95"])
    for point in sweep:
        print(point["threshold"], point["recall"], point["precision"], point["false_negatives"], point["false_positives"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--diagnostic-sample", action="store_true", help="Analyze E1's training-only sample.")
    args = parser.parse_args()
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    if not args.diagnostic_sample:
        validate(args.dataset, splits=("val",))
        if checkpoint["plan"]["manifest_sha256"] != sha256(args.dataset / "MANIFEST.json"):
            parser.error("Checkpoint dataset hash does not match selected data")
    args.output.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(2)
    model = make_experiment().get_model()
    model.load_state_dict(checkpoint["model"], strict=True)
    inspect(args.dataset, args.output, native_predictor(model, "cpu"))
