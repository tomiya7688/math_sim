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
        page.include_history = Mock()
        page.include_history.get.return_value = False
        page.history_record = None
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

    # {
    #   責務: [test_history_is_opt_in_and_cleared_on_failure: 履歴の明示選択と失敗時の消去を確認する],
    #   処理: [1: 既定と選択時の出力を確認する, 2: 無効入力で履歴が消えることを確認する],
    #   引数: [], 戻り値: []
    # }
    def test_history_is_opt_in_and_cleared_on_failure(self):
        page = self.make_page('{"a":[2,4,6],"b":[1,2,3]}', "paired")
        page.run()
        self.assertIsNone(page.history_record)
        page.include_history.get.return_value = True
        page.run()
        self.assertEqual(page.history_record["first"], "a")
        self.assertEqual(page.history_record["mode"], "paired")
        import json

        output = page.output.configure.call_args.kwargs["text"]
        self.assertEqual(
            json.loads(output.split("History: ", 1)[1]), page.history_record
        )
        page.data.get.return_value = "{"
        page.run()
        self.assertIsNone(page.history_record)
