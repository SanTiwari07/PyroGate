from typing import Protocol

import numpy as np

from .safety_gate import Detection


class ModelUnavailable(RuntimeError):
    pass


class Detector(Protocol):
    """An ONNX adapter supplies canonical classes and normalized xyxy boxes."""

    version: str | None

    def detect(self, rgb: np.ndarray) -> list[Detection]: ...


class UnavailableDetector:
    version = None

    def detect(self, rgb: np.ndarray) -> list[Detection]:
        raise ModelUnavailable
