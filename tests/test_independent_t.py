"""Reference cases for independent Welch t statistics."""

import math
import unittest

from math_sim.statistics.independent_t import independent_t


class IndependentTests(unittest.TestCase):
    def test_reference(self):
        result = independent_t([1, 2, 3, None], [4, 5, 6, 7, float("nan")])
        self.assertAlmostEqual(result.statistic, -7 / math.sqrt(3))
        self.assertAlmostEqual(result.degrees_of_freedom, 243 / 49)
        self.assertEqual((result.valid_count_a, result.valid_count_b), (3, 4))
        self.assertEqual((result.missing_count_a, result.missing_count_b), (1, 1))
        self.assertAlmostEqual(result.effect_size, -3.5 / math.sqrt(1.4))

    def test_reversal_and_offset(self):
        a, b = [1, 2, 3], [4, 5, 6, 7]
        result = independent_t(a, b)
        reverse = independent_t(b, a)
        shifted = independent_t([x + 2**53 for x in a], [x + 2**53 for x in b])
        self.assertEqual(reverse.statistic, -result.statistic)
        self.assertEqual(reverse.effect_size, -result.effect_size)
        self.assertEqual(shifted.statistic, result.statistic)

    def test_invalid(self):
        for a, b in [
            ([], [1, 2]),
            ([1], [1, 2]),
            ([1, 1], [2, 2]),
            ([1, float("inf")], [1, 2]),
        ]:
            with self.assertRaises(ValueError):
                independent_t(a, b)
        with self.assertRaises(TypeError):
            independent_t([True, 1], [1, 2])

    def test_one_constant_sample(self):
        self.assertEqual(independent_t([1, 1], [2, 4]).degrees_of_freedom, 1)

    def test_tiny_difference_with_large_variance(self):
        result = independent_t([1e-200, 1, -1], [0, 1, -1])
        self.assertGreater(result.statistic, 0)
        self.assertAlmostEqual(result.statistic / 1e-200, 1 / math.sqrt(6))
