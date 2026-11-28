"""Export a trained battery checkpoint and confirm parity on validation images."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import onnx
import onnxruntime as ort
import torch

from battery_model import EXPERIMENTAL_CLASSES, INPUT_SIZE, decode, make_experiment, native_predictor, prepare_rgb
from prepare_batteries import sha256, validate, write_json
from app.services.yolox import OUTPUT, PREPROCESSING


def cpu_session(path):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    return ort.InferenceSession(str(path), sess_options=options, providers=["CPUExecutionProvider"])


def export(data, checkpoint_path, directory):
    manifest = validate(data, splits=("val",))
    manifest_hash = sha256(data / "MANIFEST.json")
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    if checkpoint["plan"]["manifest_sha256"] != manifest_hash or checkpoint["epoch"] < 1:
        raise ValueError("Checkpoint and prepared dataset do not match")
    if checkpoint["plan"]["steps"] is not None:
        raise ValueError("Use a full-epoch checkpoint for experimental export")
    torch.set_num_threads(2)
    model = make_experiment().get_model()
    model.load_state_dict(checkpoint["model"], strict=True)
    native = native_predictor(model, "cpu")
    val = [item for item in manifest["splits"]["val"]["files"]]
    cases = []
    for label in EXPERIMENTAL_CLASSES:
        files = [item["file"] for item in val if item["class"] == label]
        cases.extend(files[index] for index in np.linspace(0, len(files) - 1, 6, dtype=int))
    bgr = cv2.imread(str(data / "val2017" / cases[0]))
    example, _ = prepare_rgb(bgr[:, :, ::-1])
    directory.mkdir(parents=True, exist_ok=True)
    graph = directory / "model.onnx"
    pending = directory / "model.pending.onnx"
    torch.onnx.export(
        model, (torch.from_numpy(example),), str(pending), input_names=["images"],
        output_names=["predictions"], opset_version=17, dynamo=False,
    )
    onnx.checker.check_model(str(pending))
    session = cpu_session(pending)
    errors, scores, coordinates = [], [], []
    for name in cases:
        bgr = cv2.imread(str(data / "val2017" / name))
        height, width = bgr.shape[:2]
        tensor, scale = prepare_rgb(bgr[:, :, ::-1])
        native_output = native(tensor)
        ort_output = session.run(["predictions"], {"images": tensor})[0]
        np.testing.assert_allclose(ort_output, native_output, rtol=2e-3, atol=2e-2)
        errors.append(float(np.abs(ort_output - native_output).max()))
        left = decode(native_output, len(EXPERIMENTAL_CLASSES), scale, width, height)
        right = decode(ort_output, len(EXPERIMENTAL_CLASSES), scale, width, height)
        if [d[0] for d in left] != [d[0] for d in right]:
            raise ValueError(f"Export detections differ by count or category on {name}")
        for (_, a, box_a), (_, b, box_b) in zip(left, right):
            np.testing.assert_allclose(box_a, box_b, atol=0.25, rtol=0)
            np.testing.assert_allclose(a, b, atol=1e-4, rtol=0)
            scores.append(abs(a - b))
            coordinates.append(max(abs(x - y) for x, y in zip(box_a, box_b)))

    metadata = {
        "schema_version": 1, "model_version": f"pyrogate-battery-alpha-e{checkpoint['epoch']}-{sha256(pending)[:8]}",
        "mode": "experimental_battery", "classes": list(EXPERIMENTAL_CLASSES), "input_size": INPUT_SIZE,
        "preprocessing": PREPROCESSING, "output": OUTPUT, "onnx_sha256": sha256(pending),
        "epoch": checkpoint["epoch"], "training_plan": checkpoint["plan"], "git_revision": checkpoint["git_revision"],
        "source": manifest["source"], "source_license": manifest["license"], "source_creators": manifest["creators"],
    }
    parity = {
        "validation_images": len(cases), "matched_detections": len(scores), "max_raw_absolute_error": max(errors),
        "max_confidence_error": max(scores, default=None), "max_box_error_px": max(coordinates, default=None),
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
    export(args.dataset, args.checkpoint, args.output)
