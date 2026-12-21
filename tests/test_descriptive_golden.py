"""Independent hand-calculated descriptive statistics reference cases."""

import math
import unittest

from math_sim.statistics.descriptive import describe_numeric, quantile


class DescriptiveGoldenTests(unittest.TestCase):
    def test_hand_calculated_reference(self):
        # Sum of squares is 84; centered sum of squares is 84 - 4 * 3.5**2 = 35.
        values = [8, None, 2, math.nan, 0, 4]
        result = describe_numeric(values)
        self.assertEqual(
            (result.count, result.valid_count, result.missing_count), (6, 4, 2)
        )
        self.assertEqual((result.mean, result.median, result.total), (3.5, 3, 14))
        self.assertEqual((result.minimum, result.maximum), (0, 8))
        self.assertEqual(
            (result.q1, result.q3, result.iqr, result.mad), (1.5, 5, 3.5, 2)
        )
        self.assertEqual(result.variance, 35 / 4)
        self.assertTrue(math.isclose(result.stddev, math.sqrt(35 / 4), rel_tol=1e-15))
        sample = describe_numeric(values, sample=True)
        self.assertEqual(sample.variance, 35 / 3)
        self.assertTrue(math.isclose(sample.stddev, math.sqrt(35 / 3), rel_tol=1e-15))

    def test_quantile_endpoints_and_missing(self):
        values = [None, 8, 2, math.nan, 0, 4]
        for probability, expected in ((0, 0), (0.25, 1.5), (0.5, 3), (0.75, 5), (1, 8)):
            with self.subTest(probability=probability):
                self.assertEqual(quantile(values, probability), expected)
        self.assertIsNone(quantile([None, math.nan], 0.5))

    def test_finite_extremes_and_invalid_values(self):
        # Equal large values have zero variance without squaring the raw values.
        result = describe_numeric([1e150, 1e150])
        self.assertEqual((result.variance, result.stddev, result.mad), (0, 0, 0))
        for value in (math.inf, -math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError):
                describe_numeric([value])
        for value in (True, "2"):
            with self.subTest(value=value), self.assertRaises(TypeError):
                describe_numeric([value])
