import itertools
import math

import pytest
from pydantic import ValidationError

from app.services.safety_gate import Detection, evaluate


@pytest.mark.parametrize(("label", "conf", "cmd", "reason"), [
    ("pet_bottle", .70, "R", "VERIFIED_CLEAN"),
    ("metal_can", 1, "R", "VERIFIED_CLEAN"),
    ("paper_cardboard", .699, "H", "SUBTHRESHOLD_RECYCLE"),
    ("paper_cardboard", .65, "H", "SUBTHRESHOLD_RECYCLE"),
    ("li_ion_cell", .55, "Q", "HAZARD:li_ion_cell"),
    ("li_ion_cell", .549, "Q", "UNCERTAIN_FAIL_SAFE"),
    ("powerbank", .35, "Q", "UNCERTAIN_FAIL_SAFE"),
    ("powerbank", .349, "H", "SUBTHRESHOLD_RECYCLE"),
])
def test_thresholds(label, conf, cmd, reason):
    result = evaluate([Detection(label=label, conf=conf)], 80)
    assert (result.cmd, result.reason, result.servo_deg) == (cmd, reason, {"R": 180, "Q": 0, "H": 90}[cmd])


def test_hazard_takes_precedence_in_every_order():
    detections = [Detection(label="pet_bottle", conf=.99), Detection(label="li_ion_cell", conf=.58),
                  Detection(label="paper_cardboard", conf=.64)]
    for order in itertools.permutations(detections):
        assert evaluate(list(order), 120).reason == "HAZARD:li_ion_cell"


def test_blur_thermal_and_missing_inputs():
    assert evaluate([], 79.999, 18).reason == "BLUR_QUALITY_FAIL"
    assert evaluate([], 80, 18).reason == "THERMAL_ANOMALY"
    assert evaluate([], 80, 17.999).reason == "NO_OBJECT_DETECTED"
    assert evaluate([], math.inf).cmd == "H"
    assert evaluate([], 80, math.nan).cmd == "H"


@pytest.mark.parametrize(("label", "conf"), [
    ("toaster", .99), ("pet_bottle", -1), ("pet_bottle", 1.1), ("pet_bottle", math.nan),
    ("pet_bottle", math.inf), ("pet_bottle", "0.99"), ("pet_bottle", True),
])
def test_invalid_detections(label, conf):
    with pytest.raises(ValidationError):
        Detection(label=label, conf=conf)
