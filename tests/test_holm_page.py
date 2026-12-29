"""Headless tests for the Holm view."""

import json
import unittest
from unittest.mock import Mock

try:
    from math_sim.ui.holm_page import HolmPage
except ModuleNotFoundError as exc:
    if exc.name not in ("tkinter", "_tkinter"):
        raise
    raise unittest.SkipTest("tkinter is unavailable") from exc


class HolmPageTests(unittest.TestCase):
    def make_page(self, data):
        page = HolmPage.__new__(HolmPage)
        page.data = Mock()
        page.data.get.return_value = data
        for name, value in (("family_name", "trial"), ("alpha", "0.05")):
            variable = Mock()
            variable.get.return_value = value
            setattr(page, name, variable)
        page.include_history = Mock()
        page.include_history.get.return_value = False
        page.history_record = None
        page._set_output = Mock()
        return page

    def test_displays_adjustments_in_input_order(self):
        page = self.make_page('[["A", 0.01], ["B", 0.04]]')
        page.run()
        output = page._set_output.call_args.args[0]
        self.assertIn("A: p=0.01, adjusted=0.02, reject", output)
        self.assertIn("B: p=0.04, adjusted=0.04, reject", output)
        self.assertLess(output.index("A:"), output.index("B:"))
        self.assertIsNone(page.history_record)

    def test_history_is_opt_in_and_cleared_on_failure(self):
        page = self.make_page('[["A", 0.01], ["B", 0.04]]')
        page.include_history.get.return_value = True
        page.run()
        output = page._set_output.call_args.args[0]
        self.assertEqual(
            json.loads(output.split("History: ", 1)[1]), page.history_record
        )
        self.assertEqual(page.history_record["family_name"], "trial")
        page.data.get.return_value = "{"
        page._set_output.reset_mock()
        page.run()
        self.assertIsNone(page.history_record)
        page._set_output.assert_called_once()
        error = page._set_output.call_args.args[0]
        self.assertIn("Expecting property name", error)
        self.assertNotIn("History:", error)

    def test_invalid_input_displays_error(self):
        for data in ("{}", '[["A", -1]]', '[["A", 0.1], ["A", 0.2]]'):
            with self.subTest(data=data):
                page = self.make_page(data)
                page.run()
                self.assertTrue(page._set_output.call_args.args[0])
                self.assertIsNone(page.history_record)

    def test_boundary_decision_preserves_precision(self):
        page = self.make_page('[["A", 0.05000001]]')
        page.run()
        output = page._set_output.call_args.args[0]
        self.assertIn("adjusted=0.05000001, do not reject", output)
