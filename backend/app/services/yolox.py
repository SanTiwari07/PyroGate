"""Image and output contract shared by training evaluation and ONNX inference."""

import cv2
import numpy as np


INPUT_SIZE = 640
CANDIDATES = 8400
EXPERIMENTAL_CLASSES = ("li_ion_cell", "pouch_battery")
CANONICAL_CLASSES = (
    "li_ion_cell",
    "pouch_battery",
    "vape_device",
    "powerbank",
    "pet_bottle",
    "metal_can",
    "paper_cardboard",
)
HAZARD_CLASSES = CANONICAL_CLASSES[:4]
RECYCLABLE_CLASSES = CANONICAL_CLASSES[4:]
MVP_CLASSES = (*EXPERIMENTAL_CLASSES, "metal_can")
DEFERRED_CLASSES = tuple(label for label in CANONICAL_CLASSES if label not in MVP_CLASSES)
PREPROCESSING = "bgr-float32-0-255-top-left-114"
OUTPUT = "decoded-cxcywh-objectness-class-probabilities"


def prepare_rgb(rgb: np.ndarray) -> tuple[np.ndarray, float]:
    height, width = rgb.shape[:2]
    scale = min(INPUT_SIZE / height, INPUT_SIZE / width)
    resized = cv2.resize(rgb[:, :, ::-1], (max(1, int(width * scale)), max(1, int(height * scale))))
    padded = np.full((INPUT_SIZE, INPUT_SIZE, 3), 114, dtype=np.uint8)
    padded[: resized.shape[0], : resized.shape[1]] = resized
    tensor = np.ascontiguousarray(padded.transpose(2, 0, 1)[None], dtype=np.float32)
    return tensor, scale


def decode(
    output: np.ndarray, count: int, scale: float, width: int, height: int, floor: float = 0.25
) -> list[tuple[int, float, tuple[float, float, float, float]]]:
    if output.shape != (1, CANDIDATES, 5 + count) or not np.isfinite(output).all():
        raise ValueError("Invalid YOLOX output shape or values")
    rows = output[0]
    scores = rows[:, 4:]
    if np.any(scores < 0) or np.any(scores > 1) or np.any(rows[:, 2:4] <= 0):
        raise ValueError("Invalid YOLOX probabilities or box sizes")
    classes = np.argmax(scores[:, 1:], axis=1)
    confidences = scores[:, 0] * scores[np.arange(len(rows)), 1 + classes]
    selected = confidences >= floor
    rows, classes, confidences = rows[selected], classes[selected], confidences[selected]
    corners = np.concatenate((rows[:, :2] - rows[:, 2:4] / 2, rows[:, :2] + rows[:, 2:4] / 2), axis=1)
    corners /= scale
    corners[:, [0, 2]] = corners[:, [0, 2]].clip(0, width)
    corners[:, [1, 3]] = corners[:, [1, 3]].clip(0, height)

    detections = []
    for class_id in range(count):
        indices = np.flatnonzero(
            (classes == class_id) & (corners[:, 2] > corners[:, 0]) & (corners[:, 3] > corners[:, 1])
        )
        boxes = corners[indices].copy()
        boxes[:, 2:] -= boxes[:, :2]
        keep = cv2.dnn.NMSBoxes(boxes.tolist(), confidences[indices].tolist(), 0, 0.45)
        for local_index in keep:
            index = indices[local_index]
            detections.append((class_id, float(confidences[index]), tuple(map(float, corners[index]))))
    return sorted(detections, key=lambda detection: detection[1], reverse=True)[:100]
