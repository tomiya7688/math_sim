"""Independent reference cases for one-sample t statistics."""

import math
import unittest

from math_sim.statistics.t_test import one_sample_t


class OneSampleTests(unittest.TestCase):
    def test_reference(self):
        # [1, 2, 3] has sample standard deviation 1.
        result = one_sample_t([1, 2, 3, None], null_mean=1)
        self.assertEqual((result.mean, result.degrees_of_freedom), (2, 2))
        self.assertEqual((result.valid_count, result.missing_count), (3, 1))
        self.assertAlmostEqual(result.statistic, math.sqrt(3))
        self.assertEqual(result.effect_size, 1)

    def test_undefined(self):
        for values in ([], [1], [2, 2], [float("inf"), 1]):
            with self.assertRaises(ValueError):
                one_sample_t(values, null_mean=0)
        with self.assertRaises(ValueError):
            one_sample_t([1, 2], null_mean=float("nan"))

    def test_large_null_mean(self):
        with self.assertRaises(ValueError):
            one_sample_t([1, 2], null_mean=10**1000)

    def test_large_common_offset(self):
        shifted = one_sample_t([float(2**53), float(2**53 + 2)], null_mean=2**53)
        baseline = one_sample_t([0.0, 2.0], null_mean=0)
        self.assertEqual(shifted.statistic, baseline.statistic)
        self.assertEqual(shifted.effect_size, baseline.effect_size)
