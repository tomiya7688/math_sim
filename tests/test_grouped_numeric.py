"""Contract tests for grouped numeric summaries."""

import unittest

from math_sim.statistics.descriptive import describe_numeric
from math_sim.statistics.grouped import describe_grouped_numeric


class GroupedNumericTests(unittest.TestCase):
    def test_groups_sorted_and_sample_variance(self):
        result = describe_grouped_numeric(
            [2, 4, None, 8, 6], ["b", "a", "a", None, "b"], sample=True
        )
        self.assertIsInstance(result, tuple)
        self.assertEqual([item.group for item in result], ["a", "b"])
        self.assertEqual(result[0].summary, describe_numeric([4, None], sample=True))
        self.assertEqual(result[1].summary, describe_numeric([2, 6], sample=True))

    def test_empty_and_missing_groups(self):
        self.assertEqual(describe_grouped_numeric([], []), ())
        self.assertEqual(describe_grouped_numeric([1], [None]), ())
        result = describe_grouped_numeric([None, float("nan")], ["a", "a"])
        self.assertEqual(result[0].summary.missing_count, 2)

    def test_mismatched_lengths(self):
        for values, groups in [([1], []), ([], ["a"])]:
            with self.subTest(values=values, groups=groups):
                with self.assertRaises(ValueError):
                    describe_grouped_numeric(iter(values), iter(groups))

    def test_invalid_groups_and_values(self):
        with self.assertRaises(TypeError):
            describe_grouped_numeric([1], [3])
        with self.assertRaises(TypeError):
            describe_grouped_numeric([True], [None])
        with self.assertRaises(ValueError):
            describe_grouped_numeric([float("inf")], [None])

    def test_iterators(self):
        result = describe_grouped_numeric(iter([1, 3]), iter(["a", "a"]))
        self.assertEqual(result[0].summary.mean, 2)
