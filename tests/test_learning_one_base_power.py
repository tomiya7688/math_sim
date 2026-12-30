"""Tests for powers with an explicit unit base."""

import unittest

from math_sim.learning.expression import Expr
from math_sim.learning.rules import remove_one_base_power
from math_sim.learning.trace import VerificationStatus


class OneBasePowerTests(unittest.TestCase):
    def test_nested_power_preserves_other_branches(self):
        exponent = Expr.symbol("x")
        source = Expr.add(Expr.constant(3), Expr.power(Expr.constant(1), exponent))
        step = remove_one_base_power(source, (1,))
        self.assertEqual(step.output_expr, Expr.add(Expr.constant(3), Expr.constant(1)))
        self.assertIs(step.input_expr, source)
        self.assertEqual(step.expression_path, (1,))
        self.assertEqual(step.rule_id, "arithmetic.remove_one_base_power")
        self.assertEqual(step.verification, VerificationStatus.CONDITIONAL)
        self.assertTrue(step.conditions)

    def test_zero_exponent(self):
        step = remove_one_base_power(Expr.power(Expr.constant(1), Expr.constant(0)))
        self.assertEqual(step.output_expr, Expr.constant(1))

    def test_invalid_targets_and_paths(self):
        source = Expr.power(Expr.symbol("x"), Expr.constant(2))
        for path in ((), (-1,), (True,), (2,), [0]):
            with self.subTest(path=path), self.assertRaises(ValueError):
                remove_one_base_power(source, path)
        with self.assertRaises(ValueError):
            remove_one_base_power(Expr.constant(1))
        with self.assertRaises(TypeError):
            remove_one_base_power("1")
