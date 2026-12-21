"""Tests for categorical summaries."""

import unittest

from math_sim.statistics.categories import describe_categories


class CategoryTests(unittest.TestCase):
    def test_counts(self):
        result = describe_categories(iter(["b", None, "a", "b"]))
        self.assertEqual((result.count, result.missing_count), (4, 1))
        self.assertEqual(
            [(c.value, c.count, c.proportion) for c in result.categories],
            [("a", 1, 1 / 3), ("b", 2, 2 / 3)],
        )

    def test_empty(self):
        self.assertEqual(describe_categories([None]).categories, ())

    def test_invalid(self):
        with self.assertRaises(TypeError):
            describe_categories([1])
