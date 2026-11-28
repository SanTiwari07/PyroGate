"""Evaluate an exported seven-class ONNX detector on validation or untouched holdout split."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import numpy as np
import cv2

from battery_model import INPUT_SIZE, evaluate, match_boxes
from export_batteries import cpu_session
from prepare_batteries import SEED, sha256, write_json
from train_seven_class import seven_class_summary, validate_seven_class
from app.services.safety_gate import Detection, evaluate as safety_decision
from app.services.yolox import CANONICAL_CLASSES, HAZARD_CLASSES


def operating_summary(scenes, confidence):
    hazard_ids = set(range(len(HAZARD_CLASSES)))
    can_id = CANONICAL_CLASSES.index("metal_can")
    counts, decisions = Counter(), {}
    by_session = defaultdict(Counter)
    for truth, detections, blur, session in scenes:
        hazard_truth = [row for row in truth if row[0] in hazard_ids]
        hazard_predictions = [d for d in detections if d[0] in hazard_ids and d[1] >= confidence]
        localized = Counter(hazard_boxes=len(hazard_truth))
        for name, aware in (("localized", False), ("exact_class", True)):
            pairs, _ = match_boxes(hazard_truth, hazard_predictions, class_aware=aware)
            localized[name] = sum(index is not None for _, index in pairs)
        counts.update(localized)
        by_session[session].update(localized)
        classes = {label for label, _ in truth}
        subgroup = "negative" if not truth else "metal_can_only" if classes == {can_id} else (
            "mixed_hazard_recyclable" if classes & hazard_ids and classes - hazard_ids
            else "hazard" if classes & hazard_ids else "other_recyclables"
        )
        outcome = safety_decision([Detection(label=CANONICAL_CLASSES[label], conf=score)
                                   for label, score, _ in detections if score >= 0.25], blur)
        route = outcome.decision if outcome.cmd != "R" else "RESCAN_HOLD"
        decisions.setdefault(subgroup, Counter())[route] += 1
        if subgroup in {"negative", "metal_can_only"}:
            by_session[session][subgroup] += 1
            by_session[session][f"{subgroup}_quarantined"] += route == "DIVERT_QUARANTINE"
    groups = list(by_session.values())

    def interval(numerator, denominator):
        sample = np.asarray([[row[numerator], row[denominator]] for row in groups if row[denominator]])
        if len(sample) < 2:
            return None
        rng = np.random.default_rng(SEED)
        totals = sample[rng.integers(0, len(sample), size=(2000, len(sample)))].sum(axis=1)
        return np.percentile(totals[:, 0] / totals[:, 1], [2.5, 97.5]).tolist()

    return {
        "hazard_one_to_one_localization_recall": counts["localized"] / counts["hazard_boxes"],
        "hazard_one_to_one_class_aware_recall": counts["exact_class"] / counts["hazard_boxes"],
        "hazard_box_counts": counts,
        "experimental_policy_routes": decisions,
        "manifest_session_bootstrap_95": {
            "hazard_localization_recall": interval("localized", "hazard_boxes"),
            "hazard_class_aware_recall": interval("exact_class", "hazard_boxes"),
            "metal_can_policy_quarantine": interval("metal_can_only_quarantined", "metal_can_only"),
            "negative_policy_quarantine": interval("negative_quarantined", "negative"),
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--split", choices=("val", "test"), default="val")
    parser.add_argument("--registration", type=Path, help="Frozen evaluation registration, required for test.")
    args = parser.parse_args()

    manifest = validate_seven_class(args.dataset, splits=(args.split,))
    graph = args.model / "model.onnx"
    if args.output.exists():
        parser.error("Choose a fresh evaluation output path")
    metadata = json.loads((args.model / "metadata.json").read_text(encoding="utf-8"))
    if metadata.get("mode") != "seven_class" or metadata.get("classes") != list(CANONICAL_CLASSES):
        parser.error("Model metadata does not match canonical seven-class mode")
    if sha256(graph) != metadata["onnx_sha256"]:
        parser.error("ONNX graph SHA-256 differs from metadata.json")
    frozen = {
        "manifest_sha256": sha256(args.dataset / "MANIFEST.json"),
        "onnx_sha256": sha256(graph),
        "confidence": 0.55,
    }
    if args.split == "test" and (not args.registration or any(
        json.loads(args.registration.read_bytes()).get(key) != value for key, value in frozen.items()
    )):
        parser.error("Register the selected graph, dataset manifest and unchanged 0.55 threshold before test evaluation")

    session = cpu_session(graph)

    def predict(tensor):
        return session.run(["predictions"], {"images": tensor})[0]

    for _ in range(5):
        predict(np.full((1, 3, INPUT_SIZE, INPUT_SIZE), 114, dtype=np.float32))

    obs_rows = []
    scenes = []
    roster = {row["file"]: row for row in manifest["splits"][args.split]["files"]}
    for name, row in roster.items():
        if sha256(args.dataset / f"{args.split}2017" / name) != row["sha256"]:
            raise ValueError(f"Frozen image checksum mismatch: {name}")

    def observe(record, bgr, truth, detections):
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        obs_rows.append((truth, detections))
        scenes.append((truth, detections, blur, roster[record["file_name"]]["session"]))

    metrics = evaluate(
        args.dataset,
        args.split,
        predict,
        threshold=frozen["confidence"],
        observe=observe,
        classes=CANONICAL_CLASSES,
    )
    metrics["all_class_localization_recall"] = metrics.pop("hazard_localization_recall")
    metrics["all_class_localization_precision"] = metrics.pop("hazard_localization_precision")
    metrics.update(seven_class_summary(metrics, obs_rows))
    metrics.update(operating_summary(scenes, frozen["confidence"]))
    if sha256(graph) != frozen["onnx_sha256"] or sha256(args.dataset / "MANIFEST.json") != frozen["manifest_sha256"]:
        raise ValueError("Frozen inputs changed during evaluation")
    metrics.update(
        manifest_specimen_ids=manifest["splits"][args.split].get("specimens"),
        manifest_session_ids=len({row["session"] for row in roster.values()}),
        source_distribution=Counter(row["source"] for row in roster.values()),
        frozen=frozen,
        model_bytes=graph.stat().st_size,
        model_version=metadata["model_version"],
        cpu_threads=2,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.output, metrics)
    print(json.dumps(metrics, indent=2))
