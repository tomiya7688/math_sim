"""Tests for the preset learning exercise application command."""

import unittest
from fractions import Fraction

from math_sim.application.learning_trace import LearningTraceCommand
from math_sim.learning.assessment import AssessmentStatus
from math_sim.learning.expression import Expr
from math_sim.learning.plan import RuleRequest


class LearningTraceCommandTests(unittest.TestCase):
    def test_exercise_names_keep_definition_order(self):
        self.assertEqual(
            LearningTraceCommand().exercise_names(),
            (
                "addition",
                "power_zero",
                "distribution",
                "like_terms",
                "factor",
                "reciprocal_cancel",
                "fraction_distribute",
            ),
        )

    def test_reciprocal_cancel_exercise_is_conditional(self):
        command = LearningTraceCommand()
        result = command.execute(
            "reciprocal_cancel", command.default_requests("reciprocal_cancel")
        )
        self.assertEqual(len(result.trace.steps), 1)
        self.assertEqual(result.trace.steps[0].output_expr, Expr.constant(1))
        self.assertEqual(result.assessment.status, AssessmentStatus.CONDITIONAL)
        self.assertTrue(result.assessment.conditions)

    def test_fraction_distribute_exercise_reaches_the_target_in_two_steps(self):
        command = LearningTraceCommand()
        result = command.execute(
            "fraction_distribute", command.default_requests("fraction_distribute")
        )
        self.assertEqual(len(result.trace.steps), 2)
        self.assertEqual(
            result.trace.steps[1].output_expr,
            Expr.add(
                Expr.multiply(Expr.constant(Fraction(1, 2)), Expr.symbol("x")),
                Expr.constant(2),
            ),
        )
        self.assertEqual(result.assessment.status, AssessmentStatus.UNVERIFIED)

    def test_factor_exercise_reaches_the_target_in_one_step(self):
        command = LearningTraceCommand()
        result = command.execute("factor", command.default_requests("factor"))
        self.assertEqual(len(result.trace.steps), 1)
        self.assertEqual(
            result.trace.steps[0].rule_id, "arithmetic.factor_common_constant"
        )
        self.assertEqual(
            result.trace.steps[0].output_expr,
            Expr.multiply(
                Expr.constant(2),
                Expr.add(
                    Expr.multiply(Expr.constant(2), Expr.symbol("x")), Expr.constant(3)
                ),
            ),
        )
        self.assertEqual(result.assessment.status, AssessmentStatus.UNVERIFIED)

    def test_like_terms_exercise_reaches_the_target_in_three_steps(self):
        command = LearningTraceCommand()
        result = command.execute("like_terms", command.default_requests("like_terms"))
        self.assertEqual(len(result.trace.steps), 3)
        self.assertEqual(
            [step.rule_id for step in result.trace.steps],
            [
                "arithmetic.distribute_multiplication",
                "arithmetic.combine_like_terms",
                "arithmetic.multiply_constants",
            ],
        )
        self.assertEqual(
            result.trace.steps[2].output_expr,
            Expr.add(
                Expr.multiply(Expr.constant(6), Expr.symbol("x")), Expr.constant(6)
            ),
        )
        self.assertEqual(result.assessment.status, AssessmentStatus.UNVERIFIED)

    def test_default_requests_solve_every_preset(self):
        command = LearningTraceCommand()
        for exercise in command.exercise_names():
            with self.subTest(exercise=exercise):
                source, target = command.expected_expressions(exercise)
                result = command.execute(exercise, command.default_requests(exercise))
                self.assertEqual(result.trace.steps[0].input_expr, source)
                self.assertEqual(result.trace.steps[-1].output_expr, target)
                self.assertIn(
                    result.assessment.status,
                    (AssessmentStatus.UNVERIFIED, AssessmentStatus.CONDITIONAL),
                )

    def test_expected_expressions_reject_unknown_exercises(self):
        command = LearningTraceCommand()
        for exercise in ("unknown", "", None, 3):
            with self.subTest(exercise=exercise), self.assertRaises(ValueError):
                command.expected_expressions(exercise)

    def test_default_requests_reject_unknown_exercises(self):
        command = LearningTraceCommand()
        for exercise in ("unknown", "", None, 3):
            with self.subTest(exercise=exercise), self.assertRaises(ValueError):
                command.default_requests(exercise)

    def test_addition_preserves_trace_and_unverified_assessment(self):
        result = LearningTraceCommand().execute(
            "addition", (RuleRequest("arithmetic.add_constants"),)
        )
        self.assertEqual(len(result.trace.steps), 1)
        self.assertEqual(result.trace.steps[0].rule_id, "arithmetic.add_constants")
        self.assertEqual(result.assessment.status, AssessmentStatus.UNVERIFIED)
        self.assertEqual(result.assessment.conditions, ())

    def test_power_zero_keeps_conditions(self):
        result = LearningTraceCommand().execute(
            "power_zero", (RuleRequest("arithmetic.remove_power_zero"),)
        )
        self.assertEqual(result.assessment.status, AssessmentStatus.CONDITIONAL)
        self.assertTrue(result.assessment.conditions)

    def test_distribution_exercise_reaches_the_target_in_two_steps(self):
        result = LearningTraceCommand().execute(
            "distribution",
            (
                RuleRequest("arithmetic.distribute_multiplication"),
                RuleRequest("arithmetic.multiply_constants", (1,)),
            ),
        )
        self.assertEqual(len(result.trace.steps), 2)
        self.assertEqual(
            [step.rule_id for step in result.trace.steps],
            ["arithmetic.distribute_multiplication", "arithmetic.multiply_constants"],
        )
        self.assertEqual(result.assessment.status, AssessmentStatus.UNVERIFIED)
        self.assertEqual(result.assessment.conditions, ())

    def test_distribution_exercise_rejects_a_partial_plan(self):
        result = LearningTraceCommand().execute(
            "distribution",
            (RuleRequest("arithmetic.distribute_multiplication"),),
        )
        self.assertEqual(result.assessment.status, AssessmentStatus.INCOMPLETE)
        self.assertEqual(len(result.trace.steps), 1)

    def test_unknown_exercise_is_rejected(self):
        for exercise in ("unknown", "", None, 3):
            with self.subTest(exercise=exercise), self.assertRaises(ValueError):
                LearningTraceCommand().execute(
                    exercise, (RuleRequest("arithmetic.add_constants"),)
                )

    def test_non_tuple_requests_are_rejected(self):
        for requests in (
            [],
            (("arithmetic.add_constants", ()),),
        ):
            with self.subTest(requests=requests), self.assertRaises(TypeError):
                LearningTraceCommand().execute("addition", requests)

    def test_request_count_bounds_are_enforced(self):
        for requests in ((), (RuleRequest("arithmetic.add_constants"),) * 65):
            with self.subTest(requests=len(requests)), self.assertRaises(ValueError):
                LearningTraceCommand().execute("addition", requests)

    def test_rule_that_cannot_apply_is_reported(self):
        with self.assertRaises(ValueError):
            LearningTraceCommand().execute(
                "addition", (RuleRequest("arithmetic.remove_power_zero"),)
            )


if __name__ == "__main__":
    unittest.main()
