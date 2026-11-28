"""Known outcomes for localization, duplicate boxes and class assignment."""

from collections import Counter
import unittest

import numpy as np

from battery_model import match_predictions
from app.services.yolox import CANDIDATES, decode


class EvaluationTest(unittest.TestCase):
    truth = [(0, (10, 10, 30, 30))]
    box = (10, 10, 30, 30)

    def test_correct_prediction(self):
        self.assertEqual(match_predictions(self.truth, [(0, .8, self.box)]), Counter({(0, 0): 1}))

    def test_missing_and_incorrect_predictions(self):
        self.assertEqual(match_predictions(self.truth, []), Counter({(0, "background"): 1}))
        actual = match_predictions(self.truth, [(0, .8, (45, 45, 55, 55))])
        self.assertEqual(actual, Counter({(0, "background"): 1, ("background", 0): 1}))

    def test_duplicate_competes_by_confidence_and_counts_as_false_positive(self):
        actual = match_predictions(self.truth, [(0, .7, self.box), (0, .8, self.box)])
        self.assertEqual(actual, Counter({(0, 0): 1, ("background", 0): 1}))

    def test_mismatched_class_cannot_steal_correct_class_match(self):
        predictions = [(1, .9, self.box), (0, .8, self.box)]
        self.assertEqual(match_predictions(self.truth, predictions),
                         Counter({(0, 1): 1, ("background", 0): 1}))
        self.assertEqual(match_predictions(self.truth, predictions, class_aware=True),
                         Counter({(0, 0): 1, ("background", 1): 1}))
        self.assertEqual(match_predictions(self.truth, predictions[:1], class_aware=True),
                         Counter({(0, "background"): 1, ("background", 1): 1}))

    def test_decode_recovers_box_multiplies_probabilities_and_suppresses_duplicates(self):
        raw = np.zeros((1, CANDIDATES, 7), dtype=np.float32)
        raw[:, :, 2:4] = 1
        raw[0, :2] = [[40, 40, 40, 40, .8, .75, .1], [40, 40, 40, 40, .6, .75, .1]]
        boxes = decode(raw, 2, scale=2, width=100, height=100)
        self.assertEqual(len(boxes), 1)
        category, score, box = boxes[0]
        self.assertEqual((category, box), (0, self.box))
        self.assertAlmostEqual(score, .6)


if __name__ == "__main__":
    unittest.main()
