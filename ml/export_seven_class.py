"""Export a trained seven-class checkpoint to ONNX and verify native/ORT parity."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import onnx
import torch

from battery_model import make_experiment, native_predictor
from export_batteries import cpu_session
from prepare_batteries import sha256, write_json
from train_seven_class import validate_seven_class
from app.services.yolox import (
    CANONICAL_CLASSES,
    HAZARD_CLASSES,
    INPUT_SIZE,
    OUTPUT,
    PREPROCESSING,
    RECYCLABLE_CLASSES,
    decode,
    prepare_rgb,
)


def export_seven(data: Path, checkpoint_path: Path, directory: Path):
    if directory.exists():
        raise ValueError("Use a fresh artifact directory")
    validate_seven_class(data, splits=("val",))
    manifest_hash = sha256(data / "MANIFEST.json")
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    if checkpoint["plan"]["manifest_sha256"] != manifest_hash or checkpoint["epoch"] < 1:
        raise ValueError("Checkpoint and dataset manifest checksum do not match")
    if checkpoint["plan"].get("steps") is not None:
        raise ValueError("Use a full-epoch checkpoint rather than a smoke-test checkpoint")
    if checkpoint["plan"].get("classes") != list(CANONICAL_CLASSES):
        raise ValueError("Checkpoint classes do not match canonical seven-class contract")

    torch.set_num_threads(2)
    model = make_experiment(CANONICAL_CLASSES).get_model()
    model.load_state_dict(checkpoint["model"], strict=True)
    native = native_predictor(model, "cpu")

    val_coco = json.loads((data / "annotations/instances_val2017.json").read_text(encoding="utf-8"))
    imgs = {im["id"]: im["file_name"] for im in val_coco["images"]}
    by_cat = {cid: [] for cid in range(len(CANONICAL_CLASSES))}
    for ann in val_coco["annotations"]:
        fn = imgs[ann["image_id"]]
        if fn not in by_cat[ann["category_id"]]:
            by_cat[ann["category_id"]].append(fn)
    cases = []
    for cid in range(len(CANONICAL_CLASSES)):
        files = by_cat[cid]
        for idx in np.linspace(0, len(files) - 1, min(2, len(files)), dtype=int):
            cases.append(files[idx])

    bgr0 = cv2.imread(str(data / "val2017" / cases[0]))
    example, _ = prepare_rgb(bgr0[:, :, ::-1])
    directory.mkdir(parents=True, exist_ok=True)
    graph = directory / "model.onnx"
    pending = directory / "model.pending.onnx"
    torch.onnx.export(
        model,
        (torch.from_numpy(example),),
        str(pending),
        input_names=["images"],
        output_names=["predictions"],
        opset_version=17,
        dynamo=False,
    )
    onnx.checker.check_model(str(pending))
    session = cpu_session(pending)

    errors, scores, coords = [], [], []
    for name in cases:
        bgr = cv2.imread(str(data / "val2017" / name))
        height, width = bgr.shape[:2]
        tensor, scale = prepare_rgb(bgr[:, :, ::-1])
        native_out = native(tensor)
        ort_out = session.run(["predictions"], {"images": tensor})[0]
        np.testing.assert_allclose(ort_out, native_out, rtol=2e-3, atol=2e-2)
        errors.append(float(np.abs(ort_out - native_out).max()))
        left = decode(native_out, len(CANONICAL_CLASSES), scale, width, height)
        right = decode(ort_out, len(CANONICAL_CLASSES), scale, width, height)
        if [d[0] for d in left] != [d[0] for d in right]:
            raise ValueError(f"ONNX export detections differ on {name}")
        for (_, a, box_a), (_, b, box_b) in zip(left, right):
            np.testing.assert_allclose(box_a, box_b, atol=0.25, rtol=0)
            np.testing.assert_allclose(a, b, atol=1e-4, rtol=0)
            scores.append(abs(a - b))
            coords.append(max(abs(x - y) for x, y in zip(box_a, box_b)))

    onnx_digest = sha256(pending)
    metadata = {
        "schema_version": 1,
        "model_version": f"pyrogate-seven-e{checkpoint['epoch']}-{onnx_digest[:8]}",
        "mode": "seven_class",
        "classes": list(CANONICAL_CLASSES),
        "hazard_classes": list(HAZARD_CLASSES),
        "recyclable_classes": list(RECYCLABLE_CLASSES),
        "input_size": INPUT_SIZE,
        "preprocessing": PREPROCESSING,
        "output": OUTPUT,
        "onnx_sha256": onnx_digest,
        "checkpoint_sha256": sha256(checkpoint_path),
        "epoch": checkpoint["epoch"],
        "training_plan": checkpoint["plan"],
        "git_revision": checkpoint["git_revision"],
    }
    parity = {
        "validation_images": len(cases),
        "input_shape": session.get_inputs()[0].shape,
        "output_shape": session.get_outputs()[0].shape,
        "matched_detections": len(scores),
        "max_raw_absolute_error": max(errors),
        "max_confidence_error": max(scores, default=None),
        "max_box_error_px": max(coords, default=None),
    }
    pending.replace(graph)
    write_json(directory / "metadata.json", metadata)
    write_json(directory / "parity.json", parity)
    print(json.dumps({"graph": str(graph), "bytes": graph.stat().st_size, **parity}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    export_seven(args.dataset, args.checkpoint, args.output)
