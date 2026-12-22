"""Reference tests for mean confidence intervals."""

import unittest

from math_sim.statistics.mean_interval import mean_confidence_interval


class MeanIntervalTests(unittest.TestCase):
    def test_reference(self):
        result = mean_confidence_interval([1, 2, 3, 4, 5, None])
        self.assertEqual(result.mean, 3)
        self.assertEqual(result.missing_count, 1)
        self.assertEqual(result.degrees_of_freedom, 4)
        self.assertAlmostEqual(result.lower, 1.0367568385, places=8)
        self.assertAlmostEqual(result.upper, 4.9632431615, places=8)

    def test_invalid(self):
        for values in ([1], [2, 2]):
            with self.assertRaises(ValueError):
                mean_confidence_interval(values)
        for confidence in (0, 1, float("nan")):
            with self.assertRaises(ValueError):
                mean_confidence_interval([1, 2], confidence=confidence)

    def test_tiny_confidence(self):
        with self.assertRaises(ValueError):
            mean_confidence_interval([1, 2], confidence=1e-30)
