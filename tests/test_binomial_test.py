"""Tests for exact binomial probabilities."""

import unittest

from math_sim.statistics.binomial_test import binomial_test


class BinomialTestTests(unittest.TestCase):
    def test_reference_values(self):
        self.assertAlmostEqual(binomial_test(3, 10, 0.5).p_value, 0.34375)
        self.assertAlmostEqual(binomial_test(3, 10, 0.5, "less").p_value, 0.171875)
        self.assertAlmostEqual(binomial_test(3, 10, 0.5, "greater").p_value, 0.9453125)
        self.assertAlmostEqual(binomial_test(2, 3, 0.25).p_value, 0.15625)

    def test_degenerate_null(self):
        self.assertEqual(binomial_test(0, 4, 0).p_value, 1)
        self.assertEqual(binomial_test(1, 4, 0).p_value, 0)
        self.assertEqual(binomial_test(1, 4, 1, "less").p_value, 0)
        self.assertEqual(binomial_test(1, 4, 1, "greater").p_value, 1)

    def test_invalid_inputs(self):
        for args in [
            (0, 0, 0.5),
            (2, 1, 0.5),
            (1, 1001, 0.5),
            (1, 2, float("nan")),
            (1, 2, 1.1),
            (1, 2, 0.5, "other"),
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                binomial_test(*args)
        for args in [(True, 2, 0.5), (1, 2.0, 0.5), (1, 2, False)]:
            with self.subTest(args=args), self.assertRaises(TypeError):
                binomial_test(*args)
