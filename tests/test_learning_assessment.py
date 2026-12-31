"""Tests for assessing learner traces against exercise anchors."""

import unittest
from dataclasses import replace

from math_sim.learning.assessment import AssessmentStatus, assess_trace
from math_sim.learning.expression import Expr, ExpressionContext
from math_sim.learning.plan import RuleRequest, execute_plan
from math_sim.learning.trace import CalculationTrace, VerificationStatus


class TraceAssessmentTests(unittest.TestCase):
    """Check learner feedback without assuming general equivalence."""

    def test_distinct_rule_paths_can_reach_same_target(self):
        c = Expr.constant
        source = Expr.add(Expr.add(c(1), c(2)), c(3))
        first = execute_plan(
            source,
            (
                RuleRequest("arithmetic.add_constants", (0,)),
                RuleRequest("arithmetic.add_constants"),
            ),
        )
        second = execute_plan(
            source,
            (
                RuleRequest("arithmetic.collect_additive_constants"),
                RuleRequest("arithmetic.add_constants"),
            ),
        )
        for trace in (first, second):
            with self.subTest(trace=trace):
                result = assess_trace(
                    trace,
                    expected_input=source,
                    expected_output=c(6),
                    expected_context=None,
                )
                self.assertIs(result.status, AssessmentStatus.UNVERIFIED)

    def test_conditional_step_remains_conditional(self):
        source = Expr.power(Expr.symbol("x"), Expr.constant(0))
        context = ExpressionContext("real", ("x != 0",), "standard", ("x",))
        trace = execute_plan(
            source, (RuleRequest("arithmetic.remove_power_zero"),), context
        )
        result = assess_trace(
            trace,
            expected_input=source,
            expected_output=Expr.constant(1),
            expected_context=context,
        )
        self.assertIs(result.status, AssessmentStatus.CONDITIONAL)

    def test_mixed_conditions_and_unverified_steps_are_reported(self):
        c = Expr.constant
        source = Expr.add(Expr.power(Expr.symbol("x"), c(0)), Expr.add(c(2), c(3)))
        trace = execute_plan(
            source,
            (
                RuleRequest("arithmetic.remove_power_zero", (0,)),
                RuleRequest("arithmetic.add_constants", (1,)),
            ),
        )
        result = assess_trace(
            trace,
            expected_input=source,
            expected_output=Expr.add(c(1), c(5)),
            expected_context=None,
        )
        self.assertIs(result.status, AssessmentStatus.CONDITIONAL)
        self.assertTrue(result.conditions)
        self.assertIn("unverified", result.message)

    def test_valid_prefix_is_incomplete(self):
        c = Expr.constant
        source = Expr.add(Expr.add(c(1), c(2)), c(3))
        trace = execute_plan(source, (RuleRequest("arithmetic.add_constants", (0,)),))
        result = assess_trace(
            trace, expected_input=source, expected_output=c(6), expected_context=None
        )
        self.assertIs(result.status, AssessmentStatus.INCOMPLETE)

    def test_incomplete_trace_preserves_conditions(self):
        c = Expr.constant
        source = Expr.add(Expr.power(Expr.symbol("x"), c(0)), c(2))
        trace = execute_plan(
            source, (RuleRequest("arithmetic.remove_power_zero", (0,)),)
        )
        result = assess_trace(
            trace, expected_input=source, expected_output=c(3), expected_context=None
        )
        self.assertIs(result.status, AssessmentStatus.INCOMPLETE)
        self.assertEqual(result.conditions, trace.steps[0].conditions)
        self.assertTrue(result.conditions)

    def test_forged_step_and_wrong_anchors_are_invalid(self):
        c = Expr.constant
        source = Expr.add(c(1), c(2))
        trace = execute_plan(source, (RuleRequest("arithmetic.add_constants"),))
        forged = CalculationTrace((replace(trace.steps[0], output_expr=c(4)),))
        promoted = CalculationTrace(
            (replace(trace.steps[0], verification=VerificationStatus.VERIFIED),)
        )
        for candidate, expected_input, context in (
            (forged, source, None),
            (promoted, source, None),
            (trace, Expr.add(c(2), c(1)), None),
            (trace, source, ExpressionContext("real")),
        ):
            with self.subTest(candidate=candidate, context=context):
                result = assess_trace(
                    candidate,
                    expected_input=expected_input,
                    expected_output=c(3),
                    expected_context=context,
                )
                self.assertIs(result.status, AssessmentStatus.INVALID)

    def test_invalid_argument_types_raise(self):
        c = Expr.constant
        source = Expr.add(c(1), c(2))
        trace = execute_plan(source, (RuleRequest("arithmetic.add_constants"),))
        valid = dict(expected_input=source, expected_output=c(3), expected_context=None)
        for candidate, overrides in (
            (None, {}),
            (trace, {"expected_input": None}),
            (trace, {"expected_output": "3"}),
            (trace, {"expected_context": "real"}),
        ):
            with self.subTest(overrides=overrides), self.assertRaises(TypeError):
                assess_trace(candidate, **(valid | overrides))
