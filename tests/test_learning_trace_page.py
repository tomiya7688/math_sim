"""Headless regression tests for the learning trace view."""

import json
import unittest
from unittest.mock import Mock, patch

try:
    from math_sim.application.learning_trace import LearningTraceCommand
    from math_sim.learning.assessment import AssessmentStatus, TraceAssessment
    from math_sim.learning.expression import Expr
    from math_sim.learning.plan import RuleRequest
    from math_sim.learning.trace import CalculationStep, CalculationTrace
    from math_sim.ui.learning_trace_page import LearningTracePage
except ModuleNotFoundError as exc:
    if exc.name not in ("tkinter", "_tkinter"):
        raise
    raise unittest.SkipTest("tkinter unavailable") from exc


class LearningTracePageTests(unittest.TestCase):
    def make_page(self, rules, exercise="addition"):
        page = LearningTracePage.__new__(LearningTracePage)
        page._command_factory = LearningTraceCommand
        page.exercise = Mock()
        page.exercise.get.return_value = exercise
        page.rules = Mock()
        page.rules.get.return_value = rules
        page.output = Mock()
        page.hints = Mock()
        page.hints.winfo_children.return_value = []
        page.result = None
        page.step_index = 0
        page.play_job = None
        page.after = Mock(return_value="job-1")
        page.after_cancel = Mock()
        return page

    def rendered(self, page):
        return page.output.configure.call_args.kwargs["text"]

    def two_step_result(self):
        steps = (
            CalculationStep(
                "step-one",
                Expr.add(Expr.constant(2), Expr.constant(3)),
                Expr.constant(5),
                (),
                "説明",
            ),
            CalculationStep("step-two", Expr.constant(5), Expr.constant(6), (), "説明"),
        )
        assessment = TraceAssessment(AssessmentStatus.UNVERIFIED, (), "message")
        return Mock(trace=CalculationTrace(steps), assessment=assessment)

    def make_builder_page(
        self, rules, rule_id="arithmetic.factor_common_constant", path=""
    ):
        page = self.make_page(rules)
        page.rule_choice = Mock()
        page.rule_choice.get.return_value = rule_id
        page.path_text = Mock()
        page.path_text.get.return_value = path
        return page

    def test_add_step_appends_the_selected_rule(self):
        page = self.make_builder_page(
            '[{"rule_id": "arithmetic.add_constants", "path": []}]', path="1"
        )
        page.add_step()
        written = page.rules.insert.call_args.args[1]
        self.assertEqual(
            written,
            '[{"rule_id": "arithmetic.add_constants", "path": []}, '
            '{"rule_id": "arithmetic.factor_common_constant", "path": [1]}]',
        )
        page.rules.delete.assert_called_once_with("1.0", "end")
        self.assertEqual(self.rendered(page), "")

    def test_add_step_starts_from_an_empty_box(self):
        page = self.make_builder_page(
            "   ", rule_id="arithmetic.add_constants", path=" 0 , 1 "
        )
        page.add_step()
        self.assertEqual(
            page.rules.insert.call_args.args[1],
            '[{"rule_id": "arithmetic.add_constants", "path": [0, 1]}]',
        )

    def test_add_step_reports_an_invalid_path(self):
        page = self.make_builder_page("[]", path="a")
        page.add_step()
        self.assertEqual(self.rendered(page), "path must contain nonnegative integers")
        page.rules.insert.assert_not_called()

    def test_add_step_reports_invalid_existing_rules(self):
        page = self.make_builder_page("not json")
        page.add_step()
        self.assertEqual(self.rendered(page), "rules must be a JSON array")
        page.rules.insert.assert_not_called()

    def test_builder_rejects_rules_that_are_not_an_array(self):
        for payload in ("{}", "[]x", "null"):
            with self.subTest(payload=payload):
                page = self.make_builder_page(payload)
                page.add_step()
                self.assertEqual(self.rendered(page), "rules must be a JSON array")
                page.rules.insert.assert_not_called()

    def test_builder_rejects_invalid_paths_in_the_rules_box(self):
        for payload in (
            '[{"rule_id": "arithmetic.add_constants", "path": [-1]}]',
            '[{"rule_id": "arithmetic.add_constants", "path": [true]}]',
            '[{"rule_id": "arithmetic.add_constants", "path": ["1"]}]',
        ):
            with self.subTest(payload=payload):
                page = self.make_builder_page(payload)
                page.add_step()
                self.assertEqual(
                    self.rendered(page), "Expected a path of at most 64 indices"
                )
                page.rules.insert.assert_not_called()

    def test_remove_last_step_reports_invalid_rules(self):
        page = self.make_page("not json")
        page.remove_last_step()
        self.assertEqual(self.rendered(page), "rules must be a JSON array")
        page.rules.insert.assert_not_called()

    def test_add_step_keeps_working_after_removing_every_step(self):
        page = self.make_builder_page(
            '[{"rule_id": "arithmetic.add_constants", "path": []}]',
            rule_id="arithmetic.add_constants",
        )
        page.remove_last_step()
        self.assertEqual(page.rules.insert.call_args.args[1], "[]")
        page.rules.get.return_value = "[]"
        page.add_step()
        self.assertEqual(
            page.rules.insert.call_args.args[1],
            '[{"rule_id": "arithmetic.add_constants", "path": []}]',
        )

    def test_add_step_stops_at_the_rule_limit(self):
        page = self.make_builder_page(
            json.dumps(
                [{"rule_id": "arithmetic.add_constants", "path": []} for _ in range(64)]
            )
        )
        page.add_step()
        self.assertEqual(self.rendered(page), "Expected between 1 and 64 rules")
        page.rules.insert.assert_not_called()

    def test_successful_add_clears_previous_errors_and_hints(self):
        page = self.make_page('[{"rule_id": "arithmetic.add_constants", "path": []}]')
        stale = Mock()
        page.hints.winfo_children.return_value = [stale]
        page.output.configure(text="old error")
        page.add_hint_step(RuleRequest("arithmetic.combine_like_terms", (0,)))
        stale.destroy.assert_called_once_with()
        self.assertEqual(self.rendered(page), "")

    def test_add_step_clears_stale_hints(self):
        page = self.make_builder_page(
            '[{"rule_id": "arithmetic.add_constants", "path": []}]'
        )
        stale = Mock()
        page.hints.winfo_children.return_value = [stale]
        page.add_step()
        stale.destroy.assert_called_once_with()

    def test_remove_last_step_keeps_the_earlier_steps(self):
        page = self.make_page(
            '[{"rule_id": "arithmetic.add_constants", "path": []}, '
            '{"rule_id": "arithmetic.multiply_constants", "path": [1]}]'
        )
        page.remove_last_step()
        self.assertEqual(
            page.rules.insert.call_args.args[1],
            '[{"rule_id": "arithmetic.add_constants", "path": []}]',
        )

    def test_remove_last_step_on_the_only_step_writes_an_empty_list(self):
        page = self.make_page('[{"rule_id": "arithmetic.add_constants", "path": []}]')
        page.remove_last_step()
        self.assertEqual(page.rules.insert.call_args.args[1], "[]")

    def test_remove_last_step_without_steps_explains_the_state(self):
        page = self.make_page("   ")
        page.remove_last_step()
        self.assertEqual(self.rendered(page), "There are no steps to remove")
        page.rules.insert.assert_not_called()

    def test_solve_exercise_fills_a_working_plan(self):
        page = self.make_page("", exercise="like_terms")
        page.solve_exercise()
        written = json.loads(page.rules.insert.call_args.args[1])
        self.assertEqual(len(written), 3)
        result = LearningTraceCommand().execute(
            "like_terms",
            tuple(
                RuleRequest(entry["rule_id"], tuple(entry["path"])) for entry in written
            ),
        )
        self.assertEqual(result.assessment.status, AssessmentStatus.UNVERIFIED)

    def test_solve_exercise_reports_unknown_exercises(self):
        page = self.make_page("", exercise="unknown")
        page.solve_exercise()
        self.assertEqual(self.rendered(page), "Unknown exercise")

    def test_hint_actions_name_the_suggested_steps(self):
        page = self.make_page("", exercise="addition")
        page.result = None
        actions = page.hint_actions()
        self.assertIn(
            (
                "arithmetic.add_constants at path []",
                RuleRequest("arithmetic.add_constants"),
            ),
            actions,
        )

    def test_hint_actions_use_the_displayed_step_output(self):
        steps = (
            CalculationStep(
                "step-one",
                Expr.constant(5),
                Expr.add(Expr.constant(2), Expr.constant(3)),
                (),
                "説明",
            ),
        )
        assessment = TraceAssessment(AssessmentStatus.UNVERIFIED, (), "message")
        page = self.make_page("", exercise="unknown")
        page.result = Mock(trace=CalculationTrace(steps), assessment=assessment)
        page.step_index = 0
        labels = [label for label, _ in page.hint_actions()]
        self.assertIn("arithmetic.add_constants at path []", labels)

    def test_suggest_steps_renders_a_button_per_hint(self):
        page = self.make_page("", exercise="addition")
        page.result = None
        page.hints = Mock()
        page.hints.winfo_children.return_value = []
        with patch("math_sim.ui.learning_trace_page.tk.Button") as button:
            page.suggest_steps()
        button.return_value.pack.assert_called_once_with(anchor="w")
        self.assertIn(
            "arithmetic.add_constants at path []", button.call_args.kwargs["text"]
        )
        command = button.call_args.kwargs["command"]
        page.rules = Mock()
        page.rules.get.return_value = "[]"
        command()
        self.assertEqual(
            page.rules.insert.call_args.args[1],
            '[{"rule_id": "arithmetic.add_constants", "path": []}]',
        )

    def test_suggest_steps_reports_unknown_exercises(self):
        page = self.make_page("", exercise="unknown")
        page.result = None
        page.hints = Mock()
        page.hints.winfo_children.return_value = []
        with patch("math_sim.ui.learning_trace_page.tk.Label") as label:
            page.suggest_steps()
        self.assertEqual(label.call_args.kwargs["text"], "Unknown exercise")

    def test_add_hint_step_appends_the_hint_and_reports_invalid_rules(self):
        page = self.make_page('[{"rule_id": "arithmetic.add_constants", "path": []}]')
        page.add_hint_step(RuleRequest("arithmetic.combine_like_terms", (0,)))
        self.assertEqual(
            page.rules.insert.call_args.args[1],
            '[{"rule_id": "arithmetic.add_constants", "path": []}, '
            '{"rule_id": "arithmetic.combine_like_terms", "path": [0]}]',
        )
        broken = self.make_page("not json")
        broken.add_hint_step(RuleRequest("arithmetic.add_constants"))
        self.assertEqual(self.rendered(broken), "rules must be a JSON array")
        broken.rules.insert.assert_not_called()

    def test_path_text_parsing(self):
        from math_sim.ui.learning_trace_page import _parse_path_text

        self.assertEqual(_parse_path_text(""), ())
        self.assertEqual(_parse_path_text("  1 "), (1,))
        self.assertEqual(_parse_path_text("0, 1"), (0, 1))
        for text in ("1,", "-1", "a", "1.0"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                _parse_path_text(text)
        with self.assertRaises(TypeError):
            _parse_path_text(3)

    def test_empty_rules_run_the_exercise_defaults(self):
        page = self.make_page("   \n")
        page.run()
        output = self.rendered(page)
        self.assertIn("Step 1/1: arithmetic.add_constants at path []", output)
        self.assertIn("(2 + 3) -> 5", output)

    def test_default_rules_follow_the_selected_exercise(self):
        page = self.make_page("", exercise="like_terms")
        page.target = Mock()
        page._fill_default_rules()
        text = page.rules.insert.call_args.args[1]
        self.assertIn("arithmetic.distribute_multiplication", text)
        self.assertIn("arithmetic.combine_like_terms", text)
        self.assertIn('"path": [1]', text)
        self.assertEqual(
            page.target.configure.call_args.kwargs["text"], "Target: ((6 * x) + 6)"
        )

    def test_unknown_exercise_keeps_the_rules_box(self):
        page = self.make_page("", exercise="unknown")
        page.target = Mock()
        page._fill_default_rules()
        page.rules.insert.assert_not_called()
        page.target.configure.assert_not_called()

    def test_first_step_is_shown_after_run(self):
        page = self.make_page('[{"rule_id": "arithmetic.add_constants", "path": []}]')
        page.run()
        output = self.rendered(page)
        self.assertIn("Step 1/1: arithmetic.add_constants at path []", output)
        self.assertIn("(2 + 3) -> 5", output)
        self.assertIn("Verification: unverified", output)
        self.assertIn("Assessment: unverified", output)

    def test_conditions_and_assessment_are_reported(self):
        page = self.make_page(
            '[{"rule_id": "arithmetic.remove_power_zero", "path": []}]',
            exercise="power_zero",
        )
        page.run()
        output = self.rendered(page)
        self.assertIn("x^0 -> 1", output)
        self.assertIn("Verification: conditional", output)
        self.assertIn("Assessment: conditional", output)
        self.assertNotIn("Conditions: none", output)
        self.assertNotIn("open conditions: none", output)

    def test_step_navigation_is_bounded(self):
        page = self.make_page('[{"rule_id": "arithmetic.add_constants", "path": []}]')
        page.run()
        page.step_index = 0
        page.show_next()
        self.assertEqual(page.step_index, 0)
        page.show_previous()
        self.assertEqual(page.step_index, 0)

    def test_navigation_before_run_explains_the_state(self):
        page = self.make_page("[]")
        page.result = None
        page.step_index = 0
        page.show_next()
        self.assertIn("Run an exercise first", self.rendered(page))

    def test_error_replaces_previous_result(self):
        page = self.make_page('[{"rule_id": "arithmetic.add_constants", "path": []}]')
        page.run()
        page.rules.get.return_value = "["
        page.run()
        self.assertIsNone(page.result)
        self.assertNotIn("Step 1/1", self.rendered(page))

    def test_editing_rules_invalidates_result_and_cancels_playback(self):
        page = self.make_page("")
        page.result = self.two_step_result()
        page.step_index = 1
        page.play_job = "job-1"
        page.rules.edit_modified.return_value = True
        page._rules_modified(None)
        page.rules.edit_modified.assert_any_call(False)
        page.after_cancel.assert_called_once_with("job-1")
        self.assertIsNone(page.result)
        self.assertIsNone(page.play_job)
        self.assertEqual(page.step_index, 0)
        self.assertEqual(self.rendered(page), "")
        page.output.reset_mock()
        page._advance_play()
        page.output.configure.assert_not_called()
        page.show_next()
        self.assertIn("Run an exercise first", self.rendered(page))

    def test_unmodified_notification_keeps_current_result(self):
        page = self.make_page("")
        result = self.two_step_result()
        page.result = result
        page.play_job = "job-1"
        page.rules.edit_modified.return_value = False
        page._rules_modified(None)
        self.assertIs(page.result, result)
        self.assertEqual(page.play_job, "job-1")
        page.after_cancel.assert_not_called()
        page.output.configure.assert_not_called()

    def test_run_resets_modified_flag_before_pending_notification(self):
        page = self.make_page("")
        page.run()
        result = page.result
        self.assertIsNotNone(result)
        page.rules.edit_modified.assert_called_with(False)
        page.rules.edit_modified.return_value = False
        page.output.reset_mock()
        page._rules_modified(None)
        self.assertIs(page.result, result)
        page.output.configure.assert_not_called()

    def test_changing_exercise_clears_result_and_pending_playback(self):
        for exercise in ("like_terms", "unknown"):
            with self.subTest(exercise=exercise):
                page = self.make_page("", exercise=exercise)
                page.target = Mock()
                page.result = self.two_step_result()
                page.step_index = 1
                page.play_job = "job-1"
                page._fill_default_rules()
                page.after_cancel.assert_called_once_with("job-1")
                self.assertIsNone(page.result)
                self.assertIsNone(page.play_job)
                self.assertEqual(page.step_index, 0)
                self.assertEqual(self.rendered(page), "")
                page._advance_play()
                self.assertEqual(self.rendered(page), "")
                page.start_play()
                self.assertIn("Run an exercise first", self.rendered(page))

    def test_empty_trace_is_reported_without_crashing(self):
        page = self.make_page('[{"rule_id": "arithmetic.add_constants", "path": []}]')
        page.result = Mock(trace=Mock(steps=()), assessment=Mock())
        page.step_index = 0
        page.show_next()
        self.assertIn("No calculation steps were recorded", self.rendered(page))
        self.assertEqual(page.step_index, 0)

    def test_first_step_returns_to_start_and_stops_play(self):
        page = self.make_page("[]")
        page.result = self.two_step_result()
        page.step_index = 1
        page.play_job = "job-1"
        page.show_first()
        self.assertEqual(page.step_index, 0)
        self.assertIn("Step 1/2: step-one", self.rendered(page))
        page.after_cancel.assert_called_once_with("job-1")
        self.assertIsNone(page.play_job)

    def test_play_advances_to_last_step_and_then_stops(self):
        page = self.make_page("[]")
        page.result = self.two_step_result()
        page.step_index = 0
        page.start_play()
        page.after.assert_called_once_with(1200, page._advance_play)
        self.assertEqual(page.play_job, "job-1")
        page.after.reset_mock()
        page._advance_play()
        self.assertEqual(page.step_index, 1)
        self.assertIn("Step 2/2: step-two", self.rendered(page))
        page.after.assert_not_called()
        self.assertIsNone(page.play_job)

    def test_play_from_last_step_restarts_at_the_beginning(self):
        page = self.make_page("[]")
        page.result = self.two_step_result()
        page.step_index = 1
        page.start_play()
        self.assertEqual(page.step_index, 0)
        page.after.assert_called_once_with(1200, page._advance_play)

    def test_stop_play_cancels_only_pending_jobs(self):
        page = self.make_page("[]")
        page.result = self.two_step_result()
        page.stop_play()
        page.after_cancel.assert_not_called()
        page.step_index = 0
        page.start_play()
        page.stop_play()
        page.after_cancel.assert_called_once_with("job-1")
        self.assertIsNone(page.play_job)

    def test_manual_step_cancels_pending_playback(self):
        for action in ("show_next", "show_previous"):
            with self.subTest(action=action):
                page = self.make_page("[]")
                page.result = self.two_step_result()
                page.step_index = 0
                page.play_job = "job-1"
                getattr(page, action)()
                page.after_cancel.assert_called_once_with("job-1")
                self.assertIsNone(page.play_job)

    def test_first_step_before_run_explains_the_state(self):
        page = self.make_page("[]")
        page.result = None
        page.step_index = 0
        page.show_first()
        self.assertIn("Run an exercise first", self.rendered(page))

    def test_play_with_empty_trace_schedules_nothing(self):
        page = self.make_page("[]")
        page.result = Mock(trace=Mock(steps=()), assessment=Mock())
        page.step_index = 0
        page.start_play()
        self.assertIn("No calculation steps were recorded", self.rendered(page))
        page.after.assert_not_called()
        self.assertIsNone(page.play_job)

    def test_play_without_result_explains_the_state(self):
        page = self.make_page("[]")
        page.result = None
        page.step_index = 0
        page.start_play()
        self.assertIn("Run an exercise first", self.rendered(page))
        page.after.assert_not_called()

    def test_invalid_rule_payloads_are_reported(self):
        for payload in (
            "{}",
            "[]",
            '[{"rule_id": "arithmetic.add_constants"}]',
            '[{"rule_id": "arithmetic.add_constants", "path": [-1]}]',
            '[{"rule_id": "arithmetic.add_constants", "path": [true]}]',
            '[{"rule_id": "unknown", "path": []}]',
            '[{"rule_id": "arithmetic.remove_power_zero", "path": []}]',
            "["
            + ",".join(['{"rule_id": "arithmetic.add_constants", "path": []}'] * 65)
            + "]",
        ):
            with self.subTest(payload=payload):
                page = self.make_page(payload)
                page.run()
                self.assertIsNone(page.result)
                self.assertTrue(self.rendered(page).strip())


if __name__ == "__main__":
    unittest.main()
