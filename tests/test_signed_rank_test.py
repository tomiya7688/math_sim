"""Tests for the exact conditional signed-rank distribution."""

from itertools import product
import unittest

from math_sim.statistics.signed_rank_test import signed_rank_test


class SignedRankTests(unittest.TestCase):
    def test_known_ranks_and_direction(self):
        result = signed_rank_test([1, -2, 3, 0], "greater")
        self.assertEqual((result.n, result.zeros), (3, 1))
        self.assertEqual((result.positive_rank, result.negative_rank), (4, 2))
        self.assertEqual(result.p_value, 3 / 8)
        self.assertEqual(signed_rank_test([1, -2, 3], "less").p_value, 6 / 8)
        self.assertEqual(signed_rank_test([1, -2, 3]).p_value, 6 / 8)

    def test_ties_against_sign_enumeration(self):
        values = [1, -1, 2, -3]
        ranks = [1.5, 1.5, 3, 4]
        observed = 4.5
        sums = [
            sum(r for r, sign in zip(ranks, signs) if sign)
            for signs in product((False, True), repeat=4)
        ]
        lower = sum(s <= observed for s in sums) / len(sums)
        upper = sum(s >= observed for s in sums) / len(sums)
        self.assertEqual(signed_rank_test(values, "less").p_value, lower)
        self.assertEqual(signed_rank_test(values, "greater").p_value, upper)
        self.assertEqual(
            signed_rank_test(values).p_value, min(1, 2 * min(lower, upper))
        )

    def test_extremes_and_invalid_inputs(self):
        self.assertEqual(signed_rank_test([1] * 50).p_value, 2 / 2**50)
        for values in ([], [0, 0], [1] * 51, [float("nan")], [float("inf")]):
            with self.assertRaises(ValueError):
                signed_rank_test(values)
        with self.assertRaises(TypeError):
            signed_rank_test([True])
        for alpha in (0, 1, float("nan")):
            with self.assertRaises(ValueError):
                signed_rank_test([1], alpha=alpha)
        with self.assertRaises(ValueError):
            signed_rank_test([1], alternative="unknown")
