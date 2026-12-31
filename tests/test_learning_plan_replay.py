"""Tests for replaying recorded calculation steps."""

import unittest
from dataclasses import replace

from math_sim.learning.expression import Expr, ExpressionContext
from math_sim.learning.plan import RuleRequest, execute_plan, validate_trace_replay
from math_sim.learning.trace import CalculationTrace, VerificationStatus


class ReplayTests(unittest.TestCase):
    """Check replay against genuine and altered traces."""

    def test_conditional_nested_plan_replays(self):
        c = Expr.constant
        source = Expr.multiply(Expr.power(Expr.symbol("x"), c(0)), c(1))
        trace = execute_plan(
            source,
            (
                RuleRequest("arithmetic.remove_power_zero", (0,)),
                RuleRequest("arithmetic.remove_multiplicative_identity"),
            ),
        )
        self.assertTrue(trace.steps[0].conditions)
        self.assertIsNone(validate_trace_replay(trace))
        self.assertIs(trace.steps[0].verification, VerificationStatus.CONDITIONAL)

    def test_altered_output_conditions_and_rule_are_rejected(self):
        c = Expr.constant
        trace = execute_plan(
            Expr.power(Expr.symbol("x"), c(0)),
            (RuleRequest("arithmetic.remove_power_zero"),),
        )
        step = trace.steps[0]
        for altered in (
            replace(step, output_expr=c(9)),
            replace(step, conditions=("invented condition",)),
            replace(step, rule_id="unknown"),
            replace(step, rule_id="arithmetic.add_constants"),
        ):
            with self.subTest(altered=altered), self.assertRaises(ValueError):
                validate_trace_replay(CalculationTrace((altered,)))

    def test_type_and_step_limit(self):
        with self.assertRaises(TypeError):
            validate_trace_replay(None)
        c = Expr.constant
        trace = execute_plan(
            Expr.add(c(1), c(2)), (RuleRequest("arithmetic.add_constants"),)
        )
        step = trace.steps[0]
        loop = replace(step, output_expr=step.input_expr)
        with self.assertRaisesRegex(ValueError, "64"):
            validate_trace_replay(CalculationTrace((loop,) * 65))

    def test_altered_verification_status_is_rejected(self):
        c = Expr.constant
        conditional = execute_plan(
            Expr.power(Expr.symbol("x"), c(0)),
            (RuleRequest("arithmetic.remove_power_zero"),),
        ).steps[0]
        unverified = execute_plan(
            Expr.add(c(1), c(2)), (RuleRequest("arithmetic.add_constants"),)
        ).steps[0]
        for step, status in (
            (conditional, VerificationStatus.VERIFIED),
            (conditional, VerificationStatus.UNVERIFIED),
            (unverified, VerificationStatus.VERIFIED),
        ):
            with (
                self.subTest(rule=step.rule_id, status=status),
                self.assertRaises(ValueError),
            ):
                validate_trace_replay(
                    CalculationTrace((replace(step, verification=status),))
                )
        with self.assertRaises(ValueError):
            replace(unverified, verification=VerificationStatus.CONDITIONAL)
        with self.assertRaises(ValueError):
            validate_trace_replay(
                CalculationTrace(
                    (
                        replace(
                            unverified,
                            verification=VerificationStatus.CONDITIONAL,
                            conditions=("invented condition",),
                        ),
                    )
                )
            )

    def test_deep_output_uses_iterative_comparison(self):
        c = Expr.constant
        source = Expr.add(c(1), c(2))
        for _ in range(400):
            source = Expr.add(source, c(0))
        trace = execute_plan(
            source, (RuleRequest("arithmetic.add_constants", (0,) * 400),)
        )
        self.assertIsNone(validate_trace_replay(trace))
        altered = replace(trace.steps[0], output_expr=c(9))
        with self.assertRaises(ValueError):
            validate_trace_replay(CalculationTrace((altered,)))

    def test_replay_can_anchor_both_ends_of_a_plan(self):
        c = Expr.constant
        source = Expr.add(c(1), c(2))
        trace = execute_plan(source, (RuleRequest("arithmetic.add_constants"),))
        self.assertIsNone(
            validate_trace_replay(
                trace, expected_input=Expr.add(c(1), c(2)), expected_output=c(3)
            )
        )
        for anchors in (
            {"expected_input": Expr.add(c(2), c(1))},
            {"expected_output": c(4)},
        ):
            with self.subTest(anchors=anchors), self.assertRaises(ValueError):
                validate_trace_replay(trace, **anchors)

    def test_replay_rejects_non_expression_anchors(self):
        c = Expr.constant
        trace = execute_plan(
            Expr.add(c(1), c(2)), (RuleRequest("arithmetic.add_constants"),)
        )
        for anchors in ({"expected_input": 3}, {"expected_output": "3"}):
            with self.subTest(anchors=anchors), self.assertRaises(TypeError):
                validate_trace_replay(trace, **anchors)

    def test_deep_anchor_comparison_is_iterative(self):
        c = Expr.constant
        source = Expr.add(c(1), c(2))
        equivalent = Expr.add(c(1), c(2))
        for _ in range(1200):
            source = Expr.add(source, c(0))
            equivalent = Expr.add(equivalent, c(0))
        trace = execute_plan(
            source, (RuleRequest("arithmetic.add_constants", (0,) * 1200),)
        )
        self.assertIsNone(validate_trace_replay(trace, expected_input=equivalent))

    def test_replay_anchors_interpretation_context(self):
        c = Expr.constant
        context = ExpressionContext("real", ("x != 0",), "standard", ("x",))
        trace = execute_plan(
            Expr.add(c(1), c(2)), (RuleRequest("arithmetic.add_constants"),), context
        )
        self.assertIsNone(validate_trace_replay(trace))
        self.assertIsNone(validate_trace_replay(trace, expected_context=context))
        self.assertIsNone(
            validate_trace_replay(replace(trace, context=None), expected_context=None)
        )
        for changed in (
            None,
            replace(context, domain="complex"),
            replace(context, assumptions=()),
            replace(context, convention="other"),
            replace(context, bound_variables=("y",)),
        ):
            with (
                self.subTest(context=changed),
                self.assertRaisesRegex(ValueError, "context"),
            ):
                validate_trace_replay(trace, expected_context=changed)
        with self.assertRaises(TypeError):
            validate_trace_replay(trace, expected_context="real")
