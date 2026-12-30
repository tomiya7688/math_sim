"""Tests for folding explicit rational bases with bounded integer powers."""

import unittest
from fractions import Fraction

from math_sim.learning.expression import Expr
from math_sim.learning.rules import fold_integer_power
from math_sim.learning.trace import VerificationStatus


class IntegerPowerTests(unittest.TestCase):
    def test_exact_results(self):
        for base, exponent, expected in (
            (2, 5, 32),
            (-3, 3, -27),
            (-3, 4, 81),
            (Fraction(-2, 3), -3, Fraction(-27, 8)),
            (Fraction(2, 3), 2, Fraction(4, 9)),
            (7, 0, 1),
            (0, 3, 0),
            (2, 64, 2**64),
            (2, -64, Fraction(1, 2**64)),
        ):
            with self.subTest(base=base, exponent=exponent):
                source = Expr.power(Expr.constant(base), Expr.constant(exponent))
                step = fold_integer_power(source)
                self.assertIs(step.input_expr, source)
                self.assertEqual(step.output_expr, Expr.constant(expected))
                self.assertEqual(step.expression_path, ())
                self.assertEqual(step.rule_id, "arithmetic.fold_integer_power")
                self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)

    def test_nested_target_preserves_other_branches(self):
        sibling = Expr.symbol("x")
        source = Expr.add(
            sibling,
            Expr.multiply(
                Expr.constant(5), Expr.power(Expr.constant(2), Expr.constant(-2))
            ),
        )
        step = fold_integer_power(source, (1, 1))
        self.assertIs(step.input_expr, source)
        self.assertEqual(step.expression_path, (1, 1))
        self.assertEqual(
            step.output_expr,
            Expr.add(
                sibling, Expr.multiply(Expr.constant(5), Expr.constant(Fraction(1, 4)))
            ),
        )
        self.assertIs(step.output_expr.args[0], sibling)

    def test_rejects_unsupported_powers(self):
        for base, exponent in (
            (Expr.constant(0), Expr.constant(0)),
            (Expr.constant(0), Expr.constant(-1)),
            (Expr.constant(2), Expr.constant(65)),
            (Expr.constant(2), Expr.constant(-65)),
            (Expr.constant(2), Expr.constant(Fraction(1, 2))),
            (Expr.constant(2), Expr.symbol("n")),
            (Expr.symbol("x"), Expr.constant(2)),
            (Expr.add(Expr.constant(1), Expr.constant(1)), Expr.constant(2)),
            (Expr.constant(2**4096), Expr.constant(1)),
            (Expr.constant(Fraction(1, 2**4096)), Expr.constant(1)),
        ):
            with (
                self.subTest(base=base, exponent=exponent),
                self.assertRaises(ValueError),
            ):
                fold_integer_power(Expr.power(base, exponent))
        with self.assertRaises(ValueError):
            fold_integer_power(Expr.constant(2))

    def test_rejects_invalid_paths_and_input(self):
        source = Expr.power(Expr.constant(2), Expr.constant(3))
        for path in ((-1,), (True,), (2,), (0,), [0]):
            with self.subTest(path=path), self.assertRaises(ValueError):
                fold_integer_power(source, path)
        with self.assertRaises(TypeError):
            fold_integer_power("2")
