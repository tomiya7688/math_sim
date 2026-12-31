"""Tests for explicit identity-removal plan requests."""

import unittest
from fractions import Fraction

from math_sim.learning.expression import Expr, ExpressionContext
from math_sim.learning.plan import RuleRequest, execute_plan
from math_sim.learning.trace import VerificationStatus

ADD = "arithmetic.remove_additive_identity"
MULTIPLY = "arithmetic.remove_multiplicative_identity"


class LearningPlanIdentityTests(unittest.TestCase):
    """Check identity dispatch and preservation in explicit plans."""

    def test_nary_nested_removal_preserves_order_and_shared_branches(self):
        c = Expr.constant
        x, y = Expr.symbol("x"), Expr.symbol("y")
        shared = Expr.add(c(0), x, c(Fraction(0)), y)
        source = Expr.multiply(shared, shared, c(0))
        context = ExpressionContext("real", ())
        trace = execute_plan(source, (RuleRequest(ADD, (1,)),), context)
        step = trace.steps[0]
        self.assertIs(trace.context, context)
        self.assertIs(step.input_expr, source)
        self.assertEqual(step.rule_id, ADD)
        self.assertEqual(step.expression_path, (1,))
        self.assertEqual(step.output_expr, Expr.multiply(shared, Expr.add(x, y), c(0)))
        self.assertIs(step.output_expr.args[0], shared)
        self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)
        self.assertEqual(source.args[1], shared)

    def test_sequential_multiplicative_and_additive_removal(self):
        c = Expr.constant
        x = Expr.symbol("x")
        source = Expr.add(c(0), Expr.multiply(c(1), x, c(1)), c(0))
        trace = execute_plan(source, (RuleRequest(MULTIPLY, (1,)), RuleRequest(ADD)))
        first, second = trace.steps
        self.assertEqual(first.output_expr, Expr.add(c(0), x, c(0)))
        self.assertIs(second.input_expr, first.output_expr)
        self.assertIs(second.output_expr, x)
        self.assertEqual((first.rule_id, second.rule_id), (MULTIPLY, ADD))

    def test_all_identity_operands(self):
        c = Expr.constant
        for rule, source, expected in (
            (ADD, Expr.add(c(0), c(0), c(0)), c(0)),
            (MULTIPLY, Expr.multiply(c(1), c(1), c(1)), c(1)),
        ):
            with self.subTest(rule=rule):
                step = execute_plan(source, (RuleRequest(rule),)).steps[0]
                self.assertEqual(step.output_expr, expected)
                self.assertEqual(step.rule_id, rule)

    def test_wrong_rule_and_invalid_targets_are_rejected(self):
        c = Expr.constant
        x = Expr.symbol("x")
        for rule, source in (
            (MULTIPLY, Expr.add(c(0), x)),
            (ADD, Expr.multiply(c(1), x)),
            (MULTIPLY, Expr.add(c(0), x)),
            (ADD, Expr.multiply(c(1), x)),
            (ADD, Expr.add(x, c(1))),
            (MULTIPLY, Expr.multiply(x, c(0))),
            (ADD, x),
            (MULTIPLY, x),
        ):
            with self.subTest(rule=rule, source=source), self.assertRaises(ValueError):
                execute_plan(source, (RuleRequest(rule),))
        source = Expr.add(c(0), x)
        for path in ((-1,), (True,), (2,), (0, 0), [0]):
            with self.subTest(path=path), self.assertRaises(ValueError):
                execute_plan(source, (RuleRequest(ADD, path),))
