"""Tests for local identity removal."""

import unittest
from fractions import Fraction

from math_sim.learning.expression import Expr
from math_sim.learning.rules import fold_constants, remove_identities
from math_sim.learning.trace import CalculationTrace, VerificationStatus


class IdentityTests(unittest.TestCase):
    def test_local_removal_preserves_other_branches_and_order(self):
        x, y = Expr.symbol("x"), Expr.symbol("y")
        inner = Expr.add(Expr.constant(0), x, Expr.constant(Fraction(0)), y)
        source = Expr.multiply(inner, Expr.constant(0))
        step = remove_identities(source, (0,))
        self.assertEqual(
            step.output_expr, Expr.multiply(Expr.add(x, y), Expr.constant(0))
        )
        self.assertIs(step.input_expr, source)
        self.assertEqual(step.expression_path, (0,))
        self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)
        self.assertEqual(source.args[0], inner)

    def test_all_and_single_remaining(self):
        x = Expr.symbol("x")
        self.assertEqual(
            remove_identities(Expr.add(Expr.constant(0), Expr.constant(0))).output_expr,
            Expr.constant(0),
        )
        self.assertEqual(
            remove_identities(
                Expr.multiply(Expr.constant(1), Expr.constant(1))
            ).output_expr,
            Expr.constant(1),
        )
        step = remove_identities(Expr.multiply(Expr.constant(1), x))
        self.assertIs(step.output_expr, x)
        self.assertEqual(step.rule_id, "arithmetic.remove_multiplicative_identity")

    def test_no_annihilation_or_implicit_rewrite(self):
        x = Expr.symbol("x")
        source = Expr.multiply(Expr.constant(0), x)
        with self.assertRaises(ValueError):
            remove_identities(source)
        step = remove_identities(Expr.multiply(Expr.constant(1), Expr.constant(0), x))
        self.assertEqual(step.output_expr, source)

    def test_invalid_targets_and_paths(self):
        x = Expr.symbol("x")
        for path in ((-1,), (True,), (4,), (0, 0), [0]):
            with self.subTest(path=path), self.assertRaises(ValueError):
                remove_identities(Expr.add(Expr.constant(0), x), path)
        with self.assertRaises(ValueError):
            remove_identities(x)
        with self.assertRaises(TypeError):
            remove_identities("x")

    def test_trace_continuity(self):
        first = remove_identities(
            Expr.add(
                Expr.constant(0), Expr.multiply(Expr.constant(2), Expr.constant(3))
            )
        )
        second = fold_constants(first.output_expr)
        trace = CalculationTrace((first, second))
        self.assertEqual(trace.steps[-1].output_expr, Expr.constant(6))
