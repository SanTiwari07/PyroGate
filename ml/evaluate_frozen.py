"""Evaluate frozen E2 on a preregistered cohort, with specimen-level reporting."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

from battery_model import EXPERIMENTAL_CLASSES, INPUT_SIZE, evaluate, match_boxes, match_predictions
from export_batteries import cpu_session
from prepare_batteries import sha256, validate, write_json


FREEZE = Path(__file__).parent / "evidence/e2-frozen.json"
COHORT_LOCK = Path(__file__).parent / "evidence/e2-cohorts.lock.json"
CONFIDENCE = 0.55


def read_bgr(path):
    with Image.open(path) as image:
        return np.asarray(ImageOps.exif_transpose(image).convert("RGB"))[:, :, ::-1].copy()


def interval(groups):
    pairs = np.asarray([value for value in groups.values() if value[1]], dtype=np.int64)
    if len(pairs) < 2:
        return None
    rng = np.random.default_rng(42)
    samples = pairs[rng.integers(0, len(pairs), (2000, len(pairs)))].sum(axis=1)
    return np.percentile(samples[:, 0] / samples[:, 1], [2.5, 97.5]).tolist()


def verify_freeze(data, model):
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    paths = {
        ".tools/battery-e2-onnx/model.onnx": model / "model.onnx",
        ".tools/battery-e2-onnx/metadata.json": model / "metadata.json",
        ".tools/datasets/battery-v1/MANIFEST.json": data / "MANIFEST.json",
    }
    for name, path in paths.items():
        if sha256(path) != freeze["sha256"][name]:
            raise ValueError(f"Frozen file checksum mismatch: {path}")
    return freeze


def report(cohort, root, split, model, rows, freeze):
    groups = defaultdict(lambda: [0, 0])
    classes = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    strata = defaultdict(lambda: [0, 0])
    frames = Counter()

    def observe(record, bgr, truth, candidates):
        row = rows[record["file_name"]]
        predictions = [p for p in candidates if p[1] >= CONFIDENCE]
        pairs, _ = match_boxes(truth, predictions)
        matched = {i for _, i in pairs if i is not None}
        group = row["specimen"]
        groups[group][0] += len(matched)
        groups[group][1] += len(truth)
        aware = match_predictions(truth, predictions, class_aware=True)
        for index, label in enumerate(EXPERIMENTAL_CLASSES):
            classes[label][group][0] += aware[index, index]
            classes[label][group][1] += aware[index, index] + aware[index, "background"]
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        sharp = bool(cv2.Laplacian(gray, cv2.CV_64F).var() >= 80)
        quarantine = sharp and any(p[1] >= .35 for p in candidates)
        frames["images"] += 1
        frames["primary_detection_frames"] += bool(predictions)
        frames["policy_quarantine_frames"] += quarantine
        frames["policy_hold_frames"] += not quarantine
        frames["blur_hold_frames"] += not sharp
        for index, (_, (x1, y1, x2, y2)) in enumerate(truth):
            area = (x2 - x1) * (y2 - y1) / (record["width"] * record["height"])
            size = "small" if area < .02 else "medium" if area < .10 else "large"
            labels = [f"size:{size}", f"occlusion:{row.get('occlusion', 'unknown')}",
                      f"scene:{row.get('scene', 'unknown')}"]
            for label in labels:
                strata[label][0] += index in matched
                strata[label][1] += 1

    session = cpu_session(model / "model.onnx")

    def predict(tensor):
        return session.run(["predictions"], {"images": tensor})[0]

    for _ in range(5):
        predict(np.full((1, 3, INPUT_SIZE, INPUT_SIZE), 114, dtype=np.float32))

    metrics = evaluate(root, split, predict, threshold=CONFIDENCE, observe=observe, load_bgr=read_bgr)
    if cohort == "mixed_waste_unlabeled":
        # Trigger counts are observable. Missing full annotations prevent a false-positive rate.
        metrics.update(false_positives=None, false_negatives=None, per_class=None, confusion_matrix=None,
                       hazard_localization_precision=None)
    return {
        **metrics, "cohort": cohort, "supported_specimen_groups": sum(v[1] > 0 for v in groups.values()),
        "documented_groups": len(groups), "environments": sorted({r["environment"] for r in rows.values()}),
        "model_version": freeze["model_version"], "model_sha256": freeze["sha256"][".tools/battery-e2-onnx/model.onnx"],
        "model_bytes": (model / "model.onnx").stat().st_size, "cpu_threads": 2,
        "recall_ci95_specimen_bootstrap": interval(groups),
        "class_recall_ci95_specimen_bootstrap": {label: interval(data) for label, data in classes.items()},
        "specimen_tp_and_total": dict(groups), "strata_tp_and_total": dict(strata),
        "frame_policy_projection": dict(frames),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("development", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--external", type=Path, help="Audited external cohort with manifest.json and test2017")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new result path to preserve previous evidence")
    freeze = verify_freeze(args.development, args.model)
    if args.external:
        root = args.external
        manifest_path = root / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        locks = json.loads(COHORT_LOCK.read_text(encoding="utf-8"))
        if locks.get(manifest["cohort"]) != sha256(manifest_path):
            parser.error("External cohort must match its preregistered manifest checksum")
        rows = {r["file"]: r for r in manifest["files"]}
        if len(rows) != len(manifest["files"]) or not rows:
            parser.error("External file names must be unique and present")
        coco = root / "annotations/instances_test2017.json"
        if sha256(coco) != manifest["annotation_sha256"]:
            parser.error("External annotation checksum mismatch")
        expected = json.loads(coco.read_text(encoding="utf-8"))
        if {r["file_name"] for r in expected["images"]} != set(rows):
            parser.error("External annotation image list mismatch")
        source = json.loads((args.development / "MANIFEST.json").read_text(encoding="utf-8"))
        seen = {r["sha256"] for cohort in source["splits"].values() for r in cohort["files"]}
        for name, row in rows.items():
            if Path(name).name != name or row["sha256"] in seen or sha256(root / "test2017" / name) != row["sha256"]:
                parser.error(f"External image mismatch or repeated development image: {name}")
        if manifest["screened_against_manifest_sha256"] != sha256(args.development / "MANIFEST.json"):
            parser.error("External cohort has not been screened against this development manifest")
        cohort = manifest["cohort"]
    else:
        root = args.development
        manifest = validate(root, splits=("test",))
        rows = {r["file"]: {**r, "environment": "RecyBat24 controlled capture"} for r in manifest["splits"]["test"]["files"]}
        cohort = "historical_recybat24"
    metrics = report(cohort, root, "test", args.model, rows, freeze)
    verify_freeze(args.development, args.model)
    write_json(args.output, metrics)
    print(json.dumps({k: metrics[k] for k in ("cohort", "images", "boxes", "supported_specimen_groups", "hazard_localization_recall",
                                             "false_negatives", "false_positives", "latency_p50_ms", "latency_p95_ms")}, indent=2))


if __name__ == "__main__":
    main()
