"""Reference probabilities and boundaries for the exact paired sign test."""

import unittest

from math_sim.statistics.sign_test import sign_test


class SignTestTests(unittest.TestCase):
    def test_exact_two_sided_and_ties(self):
        result = sign_test([1, 2, 3, 4, 5, 6, 7, -1, -2, -3, 0, 0])
        self.assertEqual((result.positive, result.negative, result.ties), (7, 3, 2))
        self.assertEqual((result.n, result.statistic), (10, 7))
        self.assertEqual(result.alternative, "two-sided")
        self.assertEqual(result.alpha, 0.05)
        # 2 * (1 + 10 + 45 + 120) / 1024
        self.assertEqual(result.p_value, 0.34375)

    def test_tails_and_direction(self):
        values = [1] * 7 + [-1] * 3
        self.assertEqual(sign_test(values, "greater").p_value, 0.171875)
        self.assertEqual(sign_test(values, "less").p_value, 0.9453125)
        reversed_values = [-value for value in values]
        self.assertEqual(sign_test(reversed_values, "less").p_value, 0.171875)
        self.assertEqual(sign_test(reversed_values).p_value, 0.34375)

    def test_extremes_and_center(self):
        self.assertEqual(sign_test([1]).p_value, 1)
        self.assertEqual(sign_test([1] * 6).p_value, 0.03125)
        self.assertEqual(sign_test([-1] * 6, "less").p_value, 0.015625)
        self.assertEqual(sign_test([1, -1]).p_value, 1)
        self.assertEqual(sign_test([1, -1], alpha=0.1).alpha, 0.1)

    def test_invalid_inputs(self):
        for values in ([], [0, 0], [float("nan")], [float("inf")], [float("-inf")]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                sign_test(values)
        for alpha in (0, 1, -0.1, float("nan"), float("inf")):
            with self.subTest(alpha=alpha), self.assertRaises(ValueError):
                sign_test([1], alpha=alpha)
        with self.assertRaises(ValueError):
            sign_test([1], alternative="other")
        for values in ([True], ["1"]):
            with self.subTest(values=values), self.assertRaises(TypeError):
                sign_test(values)
