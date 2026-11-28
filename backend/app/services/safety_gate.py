from dataclasses import dataclass
from math import isfinite
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Label = Literal[
    "li_ion_cell", "pouch_battery", "vape_device", "powerbank",
    "pet_bottle", "metal_can", "paper_cardboard",
]
Decision = Literal["DIVERT_QUARANTINE", "ALLOW_RECYCLE", "RESCAN_HOLD"]
Source = Literal["SAMPLE_PRESET", "LIVE_AI_UPLOAD", "LIVE_AI_WEBCAM"]
HAZARDS = {"li_ion_cell", "pouch_battery", "vape_device", "powerbank"}


class Detection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    label: Label
    conf: float = Field(strict=True, ge=0, le=1, allow_inf_nan=False)
    bbox: tuple[float, float, float, float] | None = None

    @model_validator(mode="after")
    def validate_box(self):
        if self.bbox is not None:
            x1, y1, x2, y2 = self.bbox
            if not (0 <= x1 < x2 <= 1 and 0 <= y1 < y2 <= 1):
                raise ValueError("Expected normalized box with positive width and height")
        return self


@dataclass(frozen=True)
class Outcome:
    decision: Decision
    cmd: Literal["Q", "R", "H"]
    servo_deg: Literal[0, 90, 180]
    reason: str
    detection: Detection | None = None


def hold(reason: str, detection: Detection | None = None) -> Outcome:
    return Outcome("RESCAN_HOLD", "H", 90, reason, detection)


def evaluate(detections: list[Detection], blur: float, thermal: float = 0.0) -> Outcome:
    if not isfinite(blur) or blur < 0 or not isfinite(thermal) or not -20 <= thermal <= 200:
        return hold("INVALID_DETECTION_INPUT")
    if blur < 80.0:
        return hold("BLUR_QUALITY_FAIL")
    ranked = sorted(detections, key=lambda d: (-d.conf, d.label))
    top = ranked[0] if ranked else None
    if thermal >= 18.0:
        return Outcome("DIVERT_QUARANTINE", "Q", 0, "THERMAL_ANOMALY", top)
    hazard = next((d for d in ranked if d.label in HAZARDS and d.conf >= 0.55), None)
    if hazard:
        return Outcome("DIVERT_QUARANTINE", "Q", 0, f"HAZARD:{hazard.label}", hazard)
    uncertain = next((d for d in ranked if 0.35 <= d.conf < 0.65), None)
    if uncertain:
        return Outcome("DIVERT_QUARANTINE", "Q", 0, "UNCERTAIN_FAIL_SAFE", uncertain)
    if top is None:
        return hold("NO_OBJECT_DETECTED")
    clean = next((d for d in ranked if d.label not in HAZARDS and d.conf >= 0.70), None)
    if clean:
        return Outcome("ALLOW_RECYCLE", "R", 180, "VERIFIED_CLEAN", clean)
    return hold("SUBTHRESHOLD_RECYCLE", top)
