"""Load a compatible experimental ONNX export from a local directory."""

import hashlib
import json
from pathlib import Path

import numpy as np

from .safety_gate import Detection
from .yolox import (
    CANDIDATES,
    CANONICAL_CLASSES,
    EXPERIMENTAL_CLASSES,
    HAZARD_CLASSES,
    INPUT_SIZE,
    OUTPUT,
    PREPROCESSING,
    RECYCLABLE_CLASSES,
    decode,
    prepare_rgb,
)

SUPPORTED_MODES = {
    "experimental_battery": EXPERIMENTAL_CLASSES,
    "seven_class": CANONICAL_CLASSES,
}
FROZEN_VERSION = "pyrogate-seven-e3-7445578a"
FROZEN_SHA256 = "7445578a73c5abd83ebf86b677d5e6ccdc2e3dac5b3b666bd1e50447dba45729"


class ModelLoadError(ValueError):
    pass


class OnnxBatteryDetector:
    def __init__(self, directory: Path, *, require_frozen: bool = False):
        if not directory.is_dir():
            raise ModelLoadError("The selected model directory is missing or isn't a directory.")
        try:
            metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
        except OSError as exc:
            raise ModelLoadError("Cannot read metadata.json in the selected model directory.") from exc
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise ModelLoadError("metadata.json is invalid. Restore the metadata from the authorized export.") from exc
        if not isinstance(metadata, dict):
            raise ModelLoadError("metadata.json must contain a model metadata object.")
        version = metadata.get("model_version")
        mode = metadata.get("mode")
        supported = SUPPORTED_MODES.get(mode) if isinstance(mode, str) else None
        if (
            supported is None
            or metadata.get("schema_version") != 1
            or metadata.get("classes") != list(supported)
            or metadata.get("input_size") != INPUT_SIZE
            or metadata.get("preprocessing") != PREPROCESSING
            or metadata.get("output") != OUTPUT
            or not isinstance(version, str)
            or not version.strip()
            or mode == "seven_class" and (
                metadata.get("hazard_classes") != list(HAZARD_CLASSES)
                or metadata.get("recyclable_classes") != list(RECYCLABLE_CLASSES)
            )
        ):
            raise ModelLoadError("metadata.json does not match a supported ONNX detector profile.")
        expected_hash = metadata.get("onnx_sha256")
        if require_frozen and (mode, version, expected_hash) != ("seven_class", FROZEN_VERSION, FROZEN_SHA256):
            raise ModelLoadError(f"The automatically selected directory must contain {FROZEN_VERSION}.")
        self.mode = mode
        self.supported_classes = supported
        try:
            graph = (directory / "model.onnx").read_bytes()
        except OSError as exc:
            raise ModelLoadError("Cannot read model.onnx in the selected model directory.") from exc
        if hashlib.sha256(graph).hexdigest() != expected_hash:
            raise ModelLoadError("model.onnx failed SHA-256 verification against metadata.json.")

        try:
            import onnxruntime as ort
        except (ImportError, OSError) as exc:
            raise ModelLoadError("ONNX Runtime could not be imported. Check the local Python dependencies.") from exc
        try:
            options = ort.SessionOptions()
            options.intra_op_num_threads = 2
            options.inter_op_num_threads = 1
            session = ort.InferenceSession(graph, sess_options=options, providers=["CPUExecutionProvider"])
        except Exception as exc:
            raise ModelLoadError("ONNX Runtime rejected model.onnx on the CPU. Check the graph and API error log.") from exc
        inputs, outputs = session.get_inputs(), session.get_outputs()
        if (
            len(inputs) != 1 or len(outputs) != 1
            or inputs[0].name != "images" or outputs[0].name != "predictions"
            or inputs[0].type != "tensor(float)" or outputs[0].type != "tensor(float)"
            or inputs[0].shape != [1, 3, INPUT_SIZE, INPUT_SIZE]
            or outputs[0].shape != [1, CANDIDATES, 5 + len(self.supported_classes)]
        ):
            raise ModelLoadError("ONNX tensors do not match the detector contract.")
        self.session = session
        try:
            self.detect(np.full((INPUT_SIZE, INPUT_SIZE, 3), 114, dtype=np.uint8))
        except Exception as exc:
            raise ModelLoadError("The ONNX CPU inference self-check failed. See the API error log.") from exc
        self.version = version

    def detect(self, rgb: np.ndarray) -> list[Detection]:
        input_tensor, scale = prepare_rgb(rgb)
        height, width = rgb.shape[:2]
        output = self.session.run(["predictions"], {"images": input_tensor})[0]
        return [
            Detection(label=self.supported_classes[index], conf=score, bbox=(x1 / width, y1 / height, x2 / width, y2 / height))
            for index, score, (x1, y1, x2, y2) in decode(output, len(self.supported_classes), scale, width, height)
        ]
