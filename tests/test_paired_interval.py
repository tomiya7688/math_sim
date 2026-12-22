"""Reference and boundary tests for paired confidence intervals."""

import unittest

from math_sim.statistics.mean_interval import MeanInterval
from math_sim.statistics.paired_interval import paired_confidence_interval


class PairedIntervalTests(unittest.TestCase):
    def test_reference_and_missing_pairs(self):
        result = paired_confidence_interval(
            [10, 20, 30, 40, 50, None, 7],
            [11, 22, 33, 44, 55, 8, None],
        )
        self.assertIsInstance(result, MeanInterval)
        self.assertEqual(result.mean, 3)
        self.assertEqual((result.valid_count, result.missing_count), (5, 2))
        self.assertEqual(result.degrees_of_freedom, 4)
        self.assertEqual(result.confidence, 0.95)
        self.assertAlmostEqual(result.lower, 1.0367568385, places=8)
        self.assertAlmostEqual(result.upper, 4.9632431615, places=8)

    def test_direction_and_iterators(self):
        before = [1, 2, 3]
        after = [2, 4, 6]
        forward = paired_confidence_interval(iter(before), iter(after), confidence=0.9)
        reverse = paired_confidence_interval(after, before, confidence=0.9)
        self.assertEqual(forward.mean, -reverse.mean)
        self.assertAlmostEqual(forward.lower, -reverse.upper)
        self.assertAlmostEqual(forward.upper, -reverse.lower)
        self.assertEqual(forward.confidence, 0.9)
        self.assertLess(forward.lower, forward.mean)
        self.assertGreater(forward.upper, forward.mean)

    def test_invalid_pairs(self):
        for before, after in [
            ([], []),
            ([1], []),
            ([1], [2]),
            ([None, 1], [2, 3]),
            ([1, 2], [2, 3]),
            ([None, 1], [float("inf"), 3]),
        ]:
            with self.subTest(before=before, after=after):
                with self.assertRaises(ValueError):
                    paired_confidence_interval(before, after)

    def test_confidence_validation(self):
        for confidence in (0, 1, -0.1, float("nan"), float("inf"), 1e-30):
            with self.subTest(confidence=confidence):
                with self.assertRaises(ValueError):
                    paired_confidence_interval(
                        [1, 2, 3], [2, 4, 6], confidence=confidence
                    )
        for confidence in (True, "0.95", None):
            with self.subTest(confidence=confidence):
                with self.assertRaises(TypeError):
                    paired_confidence_interval(
                        [1, 2, 3], [2, 4, 6], confidence=confidence
                    )

    def test_large_differences_with_finite_interval(self):
        result = paired_confidence_interval([0, 0], [-1.5e308, 1.5e308], confidence=0.5)
        self.assertAlmostEqual(result.upper / 1.5e308, 1)
        self.assertEqual(result.lower, -result.upper)
