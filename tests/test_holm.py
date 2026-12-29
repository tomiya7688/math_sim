"""Reference cases and validation for Holm's step-down adjustment."""

import unittest

from math_sim.statistics.holm import holm_adjustment


class HolmAdjustmentTests(unittest.TestCase):
    def test_restores_input_order_and_enforces_monotonicity(self):
        result = holm_adjustment([("D", 0.04), ("A", 0.01), ("C", 0.03), ("B", 0.02)])
        self.assertEqual(result.alpha, 0.05)
        self.assertEqual(
            [item.name for item in result.comparisons], ["D", "A", "C", "B"]
        )
        for item, expected in zip(result.comparisons, [0.06, 0.04, 0.06, 0.06]):
            self.assertAlmostEqual(item.adjusted_p_value, expected)
        self.assertEqual(
            [item.reject for item in result.comparisons], [False, True, False, False]
        )
        self.assertEqual(
            [item.raw_p_value for item in result.comparisons], [0.04, 0.01, 0.03, 0.02]
        )

    def test_ties_boundaries_and_single_comparison(self):
        result = holm_adjustment(
            ((name, p) for name, p in [("a", 0), ("b", 0.4), ("c", 0.4), ("d", 1)])
        )
        self.assertEqual(
            [item.adjusted_p_value for item in result.comparisons], [0, 1, 1, 1]
        )
        self.assertTrue(result.comparisons[0].reject)
        single = holm_adjustment([("only", 0.05)])
        self.assertEqual(single.comparisons[0].adjusted_p_value, 0.05)
        self.assertTrue(single.comparisons[0].reject)

    def test_invalid_family(self):
        for comparisons in ([], [("", 0.1)], [("  ", 0.1)], [("a", 0.1), ("a", 0.2)]):
            with self.subTest(comparisons=comparisons), self.assertRaises(ValueError):
                holm_adjustment(comparisons)
        for comparisons in (
            [(1, 0.1)],
            [("a", True)],
            [("a", "0.1")],
            ["ab"],
            [("a",)],
        ):
            with self.subTest(comparisons=comparisons), self.assertRaises(TypeError):
                holm_adjustment(comparisons)
        for value in (-0.1, 1.1, float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                holm_adjustment([("a", value)])

    def test_invalid_alpha(self):
        for alpha in (0, 1, -0.1, float("nan"), float("inf")):
            with self.subTest(alpha=alpha), self.assertRaises(ValueError):
                holm_adjustment([("a", 0.1)], alpha)
        for alpha in (True, "0.05", None):
            with self.subTest(alpha=alpha), self.assertRaises(TypeError):
                holm_adjustment([("a", 0.1)], alpha)
