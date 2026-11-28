"""Attribute E2 cylindrical misses on validation using the frozen graph."""

import argparse
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

from audit_recovery_data import draw_panel
from battery_model import evaluate, iou, match_boxes
from evaluate_frozen import CONFIDENCE, read_bgr, verify_freeze
from export_batteries import cpu_session
from prepare_batteries import validate, write_json


def analyze(data, model, output):
    frozen = verify_freeze(data, model)
    validation = validate(data, splits=("val",))["splits"]["val"]
    rows = {row["file"]: row for row in validation["files"]}
    cases, panels, matched_areas = [], [], []
    session = cpu_session(model / "model.onnx")

    def observe(record, image, truth, candidates):
        retained = [row for row in candidates if row[1] >= CONFIDENCE]
        pairs, _ = match_boxes(truth, retained, class_aware=True)
        matched = {index for _, index in pairs if index is not None}
        for index, (label, target) in enumerate(truth):
            if label != 0:
                continue
            x1, y1, x2, y2 = target
            area = (x2-x1)*(y2-y1)/(record["width"]*record["height"])
            if index in matched:
                matched_areas.append(area)
                continue
            correct = [(score, iou(box, target), box) for cls, score, box in candidates if cls == 0]
            aligned = [item for item in correct if item[1] >= 0.5]
            wrong = [score for cls, score, box in retained if cls != 0 and iou(box, target) >= 0.5]
            reason = ("class_mismatch" if wrong else "low_confidence" if aligned and max(aligned)[0] < CONFIDENCE
                      else "multiple_matches" if aligned else "poor_localization" if correct else "no_cylindrical_candidate")
            specimen = rows[record["file_name"]]["specimen"]
            cases.append({"file": record["file_name"], "specimen": specimen, "reason": reason, "area_fraction": area,
                          "width": x2-x1, "height": y2-y1, "best_cyl_iou": max((t[1] for t in correct), default=0),
                          "best_aligned_cyl_score": max((t[0] for t in aligned), default=None),
                          "strongest_cyl_score": max((t[0] for t in correct), default=None)})
            preview = max(aligned or correct, default=None)
            overlay = [("cyl", preview[2], preview[0])] if preview else []
            panels.append(draw_panel(image, [("cyl", target, None)], overlay, f"{specimen} {reason}"))

    evaluate(data, "val", lambda tensor: session.run(["predictions"], {"images": tensor})[0], observe=observe,
             load_bgr=read_bgr)
    verify_freeze(data, model)
    output.mkdir(parents=True, exist_ok=False)
    if panels:
        while len(panels) % 4:
            panels.append(np.zeros_like(panels[0]))
        cv2.imwrite(str(output / "cylindrical-misses.jpg"),
                    np.vstack([np.hstack(panels[i:i+4]) for i in range(0, len(panels), 4)]))
    report = {
        "misses": len(cases), "reasons": dict(Counter(row["reason"] for row in cases)),
        "misses_by_specimen": dict(Counter(row["specimen"] for row in cases)),
        "missed_median_area": float(np.median([case["area_fraction"] for case in cases])) if cases else None,
        "matched_median_area": float(np.median(matched_areas)) if matched_areas else None,
        "cases": cases,
    }
    write_json(output / "cylindrical-misses.json", report)
    print({k: value for k, value in report.items() if k != "cases"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    analyze(args.data, args.model, args.output)
