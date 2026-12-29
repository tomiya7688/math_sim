"""Tests for Wilson score confidence intervals."""

import unittest

from math_sim.statistics.proportion_interval import proportion_interval


class ProportionIntervalTests(unittest.TestCase):
    def test_reference_values(self):
        result = proportion_interval(50, 100)
        self.assertEqual(result.estimate, 0.5)
        self.assertEqual(result.confidence, 0.95)
        self.assertAlmostEqual(result.lower, 0.4038315303659956, places=12)
        self.assertAlmostEqual(result.upper, 0.5961684696340044, places=12)

    def test_boundary_observations(self):
        zero = proportion_interval(0, 10)
        full = proportion_interval(10, 10)
        self.assertAlmostEqual(zero.lower, 0.0, places=14)
        self.assertAlmostEqual(zero.upper, 0.2775327998628892, places=12)
        self.assertAlmostEqual(full.lower, 1 - zero.upper, places=14)
        self.assertAlmostEqual(full.upper, 1.0, places=14)
        self.assertEqual(zero.estimate, 0.0)
        self.assertEqual(full.estimate, 1.0)

    def test_complement_symmetry(self):
        for confidence in (0.8, 0.95, 0.99):
            for successes in range(18):
                with self.subTest(confidence=confidence, successes=successes):
                    result = proportion_interval(successes, 17, confidence)
                    complement = proportion_interval(17 - successes, 17, confidence)
                    self.assertAlmostEqual(
                        result.lower, 1 - complement.upper, places=14
                    )
                    self.assertAlmostEqual(
                        result.upper, 1 - complement.lower, places=14
                    )
                    self.assertLessEqual(result.lower, result.estimate)
                    self.assertGreaterEqual(result.upper, result.estimate)

    def test_invalid_inputs(self):
        for args in (
            (0, 0),
            (-1, 2),
            (3, 2),
            (1, 2, 0),
            (1, 2, 1),
            (1, 2, float("nan")),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                proportion_interval(*args)
        for args in ((True, 2), (1, 2.0), (1, 2, False), (1, 2, "0.95")):
            with self.subTest(args=args), self.assertRaises(TypeError):
                proportion_interval(*args)

    def test_extreme_confidence(self):
        result = proportion_interval(1, 2, 1e-10)
        self.assertLess(result.lower, result.estimate)
        self.assertGreater(result.upper, result.estimate)
        for confidence in (float("inf"), float("-inf"), 10**400):
            with self.subTest(confidence=confidence), self.assertRaises(ValueError):
                proportion_interval(1, 2, confidence)
