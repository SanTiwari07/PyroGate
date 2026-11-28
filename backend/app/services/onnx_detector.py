"""Load a verified, battery-only ONNX export from a local directory."""

import hashlib
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort

from .safety_gate import Detection
from .yolox import CANDIDATES, EXPERIMENTAL_CLASSES, INPUT_SIZE, OUTPUT, PREPROCESSING, decode, prepare_rgb


class OnnxBatteryDetector:
    mode = "experimental_battery"
    supported_classes = EXPERIMENTAL_CLASSES

    def __init__(self, directory: Path):
        metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
        version = metadata["model_version"]
        if (
            metadata["schema_version"] != 1
            or metadata["mode"] != self.mode
            or metadata["classes"] != list(self.supported_classes)
            or metadata["input_size"] != INPUT_SIZE
            or metadata["preprocessing"] != PREPROCESSING
            or metadata["output"] != OUTPUT
            or not isinstance(version, str)
            or not version.strip()
        ):
            raise ValueError("Unsupported experimental model metadata")
        graph = (directory / "model.onnx").read_bytes()
        if hashlib.sha256(graph).hexdigest() != metadata["onnx_sha256"]:
            raise ValueError("Model hash differs from its metadata")

        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        session = ort.InferenceSession(graph, sess_options=options, providers=["CPUExecutionProvider"])
        inputs, outputs = session.get_inputs(), session.get_outputs()
        if (
            len(inputs) != 1 or len(outputs) != 1
            or inputs[0].name != "images" or outputs[0].name != "predictions"
            or inputs[0].type != "tensor(float)" or outputs[0].type != "tensor(float)"
            or inputs[0].shape != [1, 3, INPUT_SIZE, INPUT_SIZE]
            or outputs[0].shape != [1, CANDIDATES, 5 + len(self.supported_classes)]
        ):
            raise ValueError("ONNX tensors do not match the battery detector contract")
        self.session = session
        self.version = version

    def detect(self, rgb: np.ndarray) -> list[Detection]:
        input_tensor, scale = prepare_rgb(rgb)
        height, width = rgb.shape[:2]
        output = self.session.run(["predictions"], {"images": input_tensor})[0]
        return [
            Detection(label=self.supported_classes[index], conf=score, bbox=(x1 / width, y1 / height, x2 / width, y2 / height))
            for index, score, (x1, y1, x2, y2) in decode(output, len(self.supported_classes), scale, width, height)
        ]
