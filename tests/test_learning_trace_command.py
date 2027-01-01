"""Tests for the preset learning exercise application command."""

import unittest

from math_sim.application.learning_trace import LearningTraceCommand
from math_sim.learning.assessment import AssessmentStatus
from math_sim.learning.plan import RuleRequest


class LearningTraceCommandTests(unittest.TestCase):
    def test_exercise_names_keep_definition_order(self):
        self.assertEqual(
            LearningTraceCommand().exercise_names(),
            ("addition", "power_zero", "distribution"),
        )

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
