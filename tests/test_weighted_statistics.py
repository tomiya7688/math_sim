import unittest

from math_sim.statistics.weighted import weighted_mean


class WeightedMeanTests(unittest.TestCase):
    def test_weighted_and_missing(self):
        result = weighted_mean([(10, 1), (20, 3), (None, 2), (5, None)])
        self.assertEqual(
            (result.count, result.valid_count, result.missing_count), (4, 2, 2)
        )
        self.assertAlmostEqual(result.mean, 17.5)

    def test_zero_and_large_weights(self):
        self.assertIsNone(weighted_mean([(3, 0)]).mean)
        self.assertAlmostEqual(weighted_mean([(2, 1e308), (4, 1e308)]).mean, 3)

    def test_large_integer_precision(self):
        self.assertEqual(weighted_mean([(2, 10**309)]).mean, 2)
        self.assertIsNone(weighted_mean([(10**309, 0)]).mean)
        self.assertEqual(weighted_mean([(2**60 + 1, 1), (-(2**60), 1)]).mean, 0.5)

    def test_invalid(self):
        for pair, error in [
            ((1, -1), ValueError),
            ((True, 1), TypeError),
            ((1, float("inf")), ValueError),
        ]:
            with self.assertRaises(error):
                weighted_mean([pair])
        self.assertIsNone(weighted_mean([(float("nan"), 1)]).mean)
