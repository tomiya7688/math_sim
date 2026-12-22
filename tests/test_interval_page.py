"""Headless tests for interval view input and output."""

import unittest
from unittest.mock import Mock

try:
    from math_sim.ui.interval_page import IntervalPage
except ModuleNotFoundError as exc:
    if exc.name not in ("tkinter", "_tkinter"):
        raise
    raise unittest.SkipTest("tkinter is unavailable") from exc


class IntervalPageTests(unittest.TestCase):
    def make_page(self, data, mode):
        page = IntervalPage.__new__(IntervalPage)
        page.data = Mock()
        page.data.get.return_value = data
        for name, value in (
            ("dataset_id", "local"),
            ("first", "a"),
            ("second", "b"),
            ("mode", mode),
            ("confidence", "0.95"),
        ):
            variable = Mock()
            variable.get.return_value = value
            setattr(page, name, variable)
        page.output = Mock()
        return page

    def test_modes_display_first_minus_second(self):
        for mode in ("paired", "independent"):
            with self.subTest(mode=mode):
                page = self.make_page('{"a":[1,3,5],"b":[2,5,8]}', mode)
                page.run()
                self.assertIn(
                    "a − b: -2", page.output.configure.call_args.kwargs["text"]
                )

    def test_invalid_json_displays_error(self):
        page = self.make_page("{", "paired")
        page.run()
        self.assertTrue(page.output.configure.call_args.kwargs["text"])
