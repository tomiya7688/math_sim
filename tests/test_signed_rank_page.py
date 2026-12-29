"""Headless signed-rank view regression tests."""

import unittest
from unittest.mock import Mock

try:
    from math_sim.application.data_signed_rank_test import DataSignedRankTestCommand
    from math_sim.ui.signed_rank_page import SignedRankPage
except ModuleNotFoundError as exc:
    if exc.name not in ("tkinter", "_tkinter"):
        raise
    raise unittest.SkipTest("tkinter unavailable") from exc


class SignedRankPageTests(unittest.TestCase):
    def make_page(self, data):
        page = SignedRankPage.__new__(SignedRankPage)
        page._command_factory = lambda data: DataSignedRankTestCommand(lambda _: data)
        page.data = Mock()
        page.data.get.return_value = data
        for name, value in (
            ("dataset_id", "local"),
            ("first", "after"),
            ("second", "before"),
            ("alpha", "0.05"),
            ("alternative", "two-sided"),
        ):
            variable = Mock()
            variable.get.return_value = value
            setattr(page, name, variable)
        page.output = Mock()
        return page

    def test_displays_paired_result_and_missing_count(self):
        page = self.make_page('{"after":[2,3,null,4],"before":[1,1,2,1]}')
        page.run()
        output = page.output.configure.call_args.kwargs["text"]
        self.assertIn("after - before", output)
        self.assertIn("n=3, zeros=0, missing pairs=1", output)
        self.assertIn("p=0.25", output)
        self.assertIn("symmetric", output)

    def test_error_replaces_previous_result(self):
        page = self.make_page('{"after":[2],"before":[1]}')
        page.run()
        page.data.get.return_value = "{"
        page.run()
        self.assertNotIn(
            "Positive rank", page.output.configure.call_args.kwargs["text"]
        )

    def test_invalid_columns_and_alternative(self):
        page = self.make_page('{"after":[1],"before":[1]}')
        page.run()
        self.assertIn("nonzero", page.output.configure.call_args.kwargs["text"])
        page.data.get.return_value = '{"after":[2],"before":[1]}'
        page.alternative.get.return_value = "invalid"
        page.run()
        self.assertIn("alternative", page.output.configure.call_args.kwargs["text"])
