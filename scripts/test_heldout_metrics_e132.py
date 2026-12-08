"""Artificial arrays only. Never import a model or read a dataset."""
import math
import unittest

import numpy as np
from heldout_metrics_e132 import evaluate, index_unique


class HeldoutMethods(unittest.TestCase):
    def setUp(self):
        self.y = {str(i): i for i in range(10)}
        self.y["extra"] = 1
        self.onehot = {k: np.eye(10)[c] for k, c in self.y.items()}
        self.ties = {k: np.zeros(10) for k in reversed(self.y)}

    def test_metrics_and_source_pairing(self):
        r = evaluate(self.y, self.onehot, self.ties)
        self.assertEqual(r["embedding"]["macro_f1"], 1)
        self.assertAlmostEqual(r["embedding"]["balanced_crossentropy"], math.log(math.e+9)-1)
        self.assertEqual(r["posterior"]["correct"], 1)
        self.assertAlmostEqual(r["posterior"]["macro_f1"], (2/12)/10)
        self.assertAlmostEqual(r["posterior"]["balanced_crossentropy"], math.log(10))
        self.assertEqual(r["paired"]["embedding_only"], 10)
        self.assertEqual(r["paired"]["both_correct"], 1)
        self.assertAlmostEqual(r["paired"]["accuracy_difference"], 10/11)

    def test_balancing_and_extreme_logits(self):
        logits = dict(self.ties)
        logits["extra"] = np.array([1000.] + [0.] * 9)
        r = evaluate(self.y, logits, logits)
        self.assertAlmostEqual(r["embedding"]["balanced_crossentropy"], (9*math.log(10)+(math.log(10)+1000)/2)/10)
        self.assertEqual(r["paired"]["both_wrong"], 10)

    def test_rejection(self):
        with self.assertRaises(ValueError):
            index_unique([("a", 1), ("a", 2)])
        for invalid in ({}, {**self.ties, "other": np.zeros(10)}, {**self.ties, "0": [0]*9},
                        {**self.ties, "0": [float("nan")]*10}):
            with self.subTest(), self.assertRaises(ValueError):
                evaluate(self.y, self.onehot, invalid)
        with self.assertRaises(ValueError):
            evaluate({k:0 for k in self.y}, self.ties, self.ties)


if __name__ == "__main__":
    unittest.main()
