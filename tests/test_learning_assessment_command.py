"""Tests for the application command that assesses learner traces."""

import unittest
from dataclasses import replace

from math_sim.application.learning_assessment import AssessLearningTraceCommand
from math_sim.learning.assessment import AssessmentStatus, TraceAssessment
from math_sim.learning.expression import Expr, ExpressionContext
from math_sim.learning.plan import RuleRequest, execute_plan
from math_sim.learning.trace import CalculationTrace


class AssessLearningTraceCommandTests(unittest.TestCase):
    def setUp(self):
        self.command = AssessLearningTraceCommand()
        self.source = Expr.add(Expr.constant(2), Expr.constant(3))
        self.context = ExpressionContext("real", ("x is real",), bound_variables=("x",))
        self.trace = execute_plan(
            self.source, (RuleRequest("arithmetic.add_constants"),), self.context
        )

    def test_returns_assessment_for_matching_anchors(self):
        result = self.command.execute(
            self.trace,
            expected_input=self.source,
            expected_output=Expr.constant(5),
            expected_context=self.context,
        )
        self.assertIsInstance(result, TraceAssessment)
        self.assertIs(result.status, AssessmentStatus.UNVERIFIED)

    def test_distinguishes_incomplete_and_invalid(self):
        for source, target, context, status in (
            (self.source, Expr.constant(6), self.context, AssessmentStatus.INCOMPLETE),
            (
                Expr.add(Expr.constant(3), Expr.constant(2)),
                Expr.constant(5),
                self.context,
                AssessmentStatus.INVALID,
            ),
            (self.source, Expr.constant(5), None, AssessmentStatus.INVALID),
        ):
            with self.subTest(source=source, target=target, context=context):
                result = self.command.execute(
                    self.trace,
                    expected_input=source,
                    expected_output=target,
                    expected_context=context,
                )
                self.assertIs(result.status, status)

    def test_preserves_conditions_and_rejects_forged_steps(self):
        source = Expr.power(Expr.symbol("x"), Expr.constant(0))
        trace = execute_plan(source, (RuleRequest("arithmetic.remove_power_zero"),))
        result = self.command.execute(
            trace,
            expected_input=source,
            expected_output=Expr.constant(1),
            expected_context=None,
        )
        self.assertIs(result.status, AssessmentStatus.CONDITIONAL)
        self.assertEqual(result.conditions, trace.steps[0].conditions)
        forged = CalculationTrace(
            (replace(trace.steps[0], output_expr=Expr.constant(2)),)
        )
        result = self.command.execute(
            forged,
            expected_input=source,
            expected_output=Expr.constant(2),
            expected_context=None,
        )
        self.assertIs(result.status, AssessmentStatus.INVALID)

    def test_invalid_argument_types_propagate(self):
        for trace, source, target, context in (
            (None, self.source, Expr.constant(5), self.context),
            (self.trace, "2+3", Expr.constant(5), self.context),
            (self.trace, self.source, 5, self.context),
            (self.trace, self.source, Expr.constant(5), "real"),
        ):
            with (
                self.subTest(
                    trace=trace, source=source, target=target, context=context
                ),
                self.assertRaises(TypeError),
            ):
                self.command.execute(
                    trace,
                    expected_input=source,
                    expected_output=target,
                    expected_context=context,
                )


if __name__ == "__main__":
    unittest.main()
