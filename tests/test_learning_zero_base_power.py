"""Tests for powers with an explicit zero base and positive integer exponent."""

import unittest
from fractions import Fraction

from math_sim.learning.expression import Expr
from math_sim.learning.rules import remove_zero_base_positive_integer_power
from math_sim.learning.trace import VerificationStatus


class ZeroBasePositiveIntegerPowerTests(unittest.TestCase):
    def test_positive_integer_exponents(self):
        for exponent in (1, 2, 17, Fraction(3, 1)):
            with self.subTest(exponent=exponent):
                source = Expr.power(Expr.constant(0), Expr.constant(exponent))
                step = remove_zero_base_positive_integer_power(source)
                self.assertIs(step.input_expr, source)
                self.assertEqual(step.output_expr, Expr.constant(0))
                self.assertEqual(step.expression_path, ())
                self.assertEqual(
                    step.rule_id, "arithmetic.remove_zero_base_positive_integer_power"
                )
                self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)

    def test_nested_power_preserves_other_branches(self):
        sibling = Expr.symbol("x")
        source = Expr.add(
            sibling,
            Expr.multiply(
                Expr.constant(5), Expr.power(Expr.constant(0), Expr.constant(4))
            ),
        )
        step = remove_zero_base_positive_integer_power(source, (1, 1))
        self.assertIs(step.input_expr, source)
        self.assertEqual(step.expression_path, (1, 1))
        self.assertEqual(
            step.output_expr,
            Expr.add(sibling, Expr.multiply(Expr.constant(5), Expr.constant(0))),
        )
        self.assertIs(step.output_expr.args[0], sibling)

    def test_rejects_unsupported_exponents(self):
        for exponent in (
            Expr.constant(0),
            Expr.constant(-1),
            Expr.constant(Fraction(1, 2)),
            Expr.constant(Fraction(-3, 2)),
            Expr.symbol("n"),
            Expr.add(Expr.constant(1), Expr.constant(1)),
        ):
            with self.subTest(exponent=exponent), self.assertRaises(ValueError):
                remove_zero_base_positive_integer_power(
                    Expr.power(Expr.constant(0), exponent)
                )

    def test_rejects_wrong_base_kind_and_path(self):
        for source in (
            Expr.power(Expr.constant(1), Expr.constant(2)),
            Expr.power(Expr.symbol("x"), Expr.constant(2)),
            Expr.power(Expr.add(Expr.constant(0), Expr.constant(0)), Expr.constant(2)),
            Expr.constant(0),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                remove_zero_base_positive_integer_power(source)
        source = Expr.power(Expr.constant(0), Expr.constant(2))
        for path in ((-1,), (True,), (2,), (0,), [0]):
            with self.subTest(path=path), self.assertRaises(ValueError):
                remove_zero_base_positive_integer_power(source, path)
        with self.assertRaises(TypeError):
            remove_zero_base_positive_integer_power("0")
