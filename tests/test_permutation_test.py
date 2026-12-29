"""Reference properties and validation for independent permutation tests."""

import unittest

from math_sim.statistics.permutation_test import independent_permutation_test


class IndependentPermutationTestTests(unittest.TestCase):
    def test_constant_samples_and_plus_one_correction(self):
        result = independent_permutation_test([2, 2], [2, 2], resamples=19, seed=7)
        self.assertEqual(result["statistic"], 0)
        self.assertEqual(result["p_value"], 1)
        self.assertEqual(result["resamples"], 19)
        self.assertEqual(result["seed"], 7)

    def test_direction_and_reproducibility(self):
        first, second = [8, 9, 10, 11], [0, 1, 2, 3]
        options = {"resamples": 199, "seed": 123}
        greater = independent_permutation_test(
            first, second, alternative="greater", **options
        )
        less = independent_permutation_test(
            first, second, alternative="less", **options
        )
        two_sided = independent_permutation_test(first, second, **options)
        self.assertEqual(
            greater,
            independent_permutation_test(
                first, second, alternative="greater", **options
            ),
        )
        self.assertEqual(greater["statistic"], 8)
        self.assertLess(greater["p_value"], 0.1)
        self.assertEqual(less["p_value"], 1)
        self.assertGreaterEqual(two_sided["p_value"], greater["p_value"])
        self.assertGreaterEqual(greater["p_value"], 1 / 200)
        reverse = independent_permutation_test(
            second, first, alternative="less", **options
        )
        self.assertEqual(reverse["statistic"], -8)
        self.assertLess(reverse["p_value"], 0.1)

    def test_invalid_samples(self):
        for first, second in (
            ([], [1]),
            ([1], []),
            ([float("nan")], [1]),
            ([1], [float("inf")]),
        ):
            with (
                self.subTest(first=first, second=second),
                self.assertRaises(ValueError),
            ):
                independent_permutation_test(first, second)
        for first in ([True], ["1"]):
            with self.subTest(first=first), self.assertRaises(TypeError):
                independent_permutation_test(first, [1])

    def test_invalid_options(self):
        for options in ({"alternative": "other"}, {"resamples": 0}, {"resamples": -1}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                independent_permutation_test([1], [2], **options)


class PermutationReferenceTests(unittest.TestCase):
    def test_small_sample_matches_enumerated_tail(self):
        from itertools import combinations

        values = [0, 1, 2, 5, 6]
        observed = abs(11 * 3 - 3 * 2)
        numerators = [
            abs(
                sum(values[i] for i in indices) * 3
                - (sum(values) - sum(values[i] for i in indices)) * 2
            )
            for indices in combinations(range(5), 2)
        ]
        exact = sum(value >= observed for value in numerators) / len(numerators)
        result = independent_permutation_test(
            [5, 6], [0, 1, 2], resamples=9999, seed=42
        )
        self.assertAlmostEqual(result["p_value"], exact, delta=0.02)

    def test_large_integer_values_keep_distinct_order(self):
        result = independent_permutation_test([2**60 + 1], [2**60], resamples=99)
        self.assertEqual(result["statistic"], 1)
        self.assertEqual(result["p_value"], 1)
