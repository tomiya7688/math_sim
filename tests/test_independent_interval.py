"""Reference and boundary tests for Welch confidence intervals."""

import math
import unittest

from math_sim.statistics.independent_interval import independent_confidence_interval


class IndependentIntervalTests(unittest.TestCase):
    def test_constant_first_sample_reference(self):
        result = independent_confidence_interval([1, 1, None], [2, 4, float("nan")])
        self.assertEqual(result.difference, -2)
        self.assertEqual(result.degrees_of_freedom, 1)
        self.assertEqual((result.valid_count_a, result.valid_count_b), (2, 2))
        self.assertEqual((result.missing_count_a, result.missing_count_b), (1, 1))
        # Student t with one degree of freedom is the Cauchy distribution.
        critical = math.tan(math.pi * 0.475)
        self.assertAlmostEqual(result.lower, -2 - critical, places=8)
        self.assertAlmostEqual(result.upper, -2 + critical, places=8)

    def test_reversal_and_offset(self):
        a, b = [1, 2, 3], [4, 5, 6, 7]
        result = independent_confidence_interval(iter(a), iter(b))
        reverse = independent_confidence_interval(b, a)
        shifted = independent_confidence_interval(
            [x + 2**53 for x in a], [x + 2**53 for x in b]
        )
        self.assertEqual(result.difference, -3.5)
        self.assertAlmostEqual(result.degrees_of_freedom, 243 / 49)
        self.assertEqual(reverse.lower, -result.upper)
        self.assertEqual(reverse.upper, -result.lower)
        self.assertEqual(shifted.difference, result.difference)
        self.assertEqual(shifted.lower, result.lower)

    def test_invalid(self):
        for a, b in (([1], [2, 3]), ([1, 1], [2, 2]), ([1, float("inf")], [2, 3])):
            with self.assertRaises(ValueError):
                independent_confidence_interval(a, b)
        for confidence in (0, 1, float("nan"), 1e-30):
            with self.assertRaises(ValueError):
                independent_confidence_interval([1, 2], [2, 3], confidence=confidence)
        with self.assertRaises(TypeError):
            independent_confidence_interval([True, 1], [2, 3])
        with self.assertRaises(TypeError):
            independent_confidence_interval([1, 2], [2, 3], confidence=True)

    def test_subnormal_standard_error_before_critical_value(self):
        tiny = math.ulp(0.0)
        result = independent_confidence_interval([0, tiny], [0, 0], confidence=0.95)
        self.assertGreater(result.upper, tiny)
