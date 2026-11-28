from typing import Literal

from .safety_gate import Label

ScenarioName = Literal["clean", "hazard", "uncertain", "blur", "empty", "mixed", "low_confidence"]

# Fixture inputs carry no optical bounding boxes.
SCENARIOS: dict[ScenarioName, tuple[float, list[tuple[Label, float]]]] = {
    "clean": (180.0, [("pet_bottle", 0.93)]),
    "hazard": (180.0, [("li_ion_cell", 0.89)]),
    "uncertain": (180.0, [("powerbank", 0.48)]),
    "blur": (32.0, []),
    "empty": (180.0, []),
    "mixed": (180.0, [("pet_bottle", 0.93), ("li_ion_cell", 0.58)]),
    "low_confidence": (180.0, [("paper_cardboard", 0.67)]),
}
