"""Regression tests for seeded bootstrap intervals."""

import unittest

from math_sim.statistics.bootstrap import bootstrap_mean


class BootstrapTests(unittest.TestCase):
    def test_reproducibility_and_missing(self):
        a = bootstrap_mean([1, 2, 3, None, float("nan")], seed=42, resamples=100)
        self.assertEqual(
            a, bootstrap_mean([1, 2, 3, None, float("nan")], seed=42, resamples=100)
        )
        self.assertEqual((a.mean, a.valid_count, a.missing_count), (2, 3, 2))
        self.assertLessEqual(a.lower, a.upper)

    def test_constant_and_empty(self):
        a = bootstrap_mean([7], seed=1, resamples=2)
        self.assertEqual((a.mean, a.lower, a.upper), (7, 7, 7))
        self.assertIsNone(bootstrap_mean([], seed=1).lower)

    def test_invalid(self):
        for kwargs in (
            {"seed": True},
            {"seed": 1, "resamples": 1},
            {"seed": 1, "confidence": 1},
        ):
            with self.assertRaises((TypeError, ValueError)):
                bootstrap_mean([1], **kwargs)
        with self.assertRaises(ValueError):
            bootstrap_mean([float("inf")], seed=1)

    def test_reference_interval(self):
        from unittest.mock import patch

        with patch("math_sim.statistics.bootstrap.random.Random") as rng:
            rng.return_value.choices.side_effect = [[0, 0], [0, 2], [2, 2]]
            result = bootstrap_mean([0, 2], seed=4, resamples=3, confidence=0.5)
        self.assertEqual((result.mean, result.lower, result.upper), (1, 0.5, 1.5))
