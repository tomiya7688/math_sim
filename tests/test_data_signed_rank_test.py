"""Tests for paired dataset signed-rank integration."""

import unittest

from math_sim.application.data_signed_rank_test import DataSignedRankTestCommand


class DatasetSignedRankTests(unittest.TestCase):
    def test_missing_and_large_differences(self):
        data = {"a": [1e308, 2, None, 3], "b": [-1e308, 1, 0, 3]}
        result = DataSignedRankTestCommand(lambda _: data).execute("demo", "a", "b")
        self.assertEqual(
            (result.missing_count, result.test.zeros, result.test.n), (1, 1, 2)
        )
        self.assertEqual(result.test.positive_rank, 3)
        self.assertEqual(result.test.p_value, 0.5)

    def test_invalid_pairs(self):
        command = DataSignedRankTestCommand(lambda _: {"a": [1], "b": []})
        with self.assertRaises(ValueError):
            command.execute("demo", "a", "b")
        with self.assertRaises(ValueError):
            command.execute("demo", "a", "a")
