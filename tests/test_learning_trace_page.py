"""Headless regression tests for the learning trace view."""

import unittest
from unittest.mock import Mock

try:
    from math_sim.application.learning_trace import LearningTraceCommand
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
        return page

    def rendered(self, page):
        return page.output.configure.call_args.kwargs["text"]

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

    def test_empty_trace_is_reported_without_crashing(self):
        page = self.make_page('[{"rule_id": "arithmetic.add_constants", "path": []}]')
        page.result = Mock(trace=Mock(steps=()), assessment=Mock())
        page.step_index = 0
        page.show_next()
        self.assertIn("No calculation steps were recorded", self.rendered(page))
        self.assertEqual(page.step_index, 0)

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
