"""Check signed-rank presentation against the dataset and history contracts."""

import json
import subprocess
import sys
import unittest
from dataclasses import asdict
from unittest.mock import Mock

from math_sim.application.data_signed_rank_test import DataSignedRankTestCommand

try:
    from math_sim.ui.signed_rank_page import SignedRankPage
except ModuleNotFoundError as exc:
    if exc.name not in ("tkinter", "_tkinter"):
        raise
    raise unittest.SkipTest("tkinter unavailable") from exc


class SignedRankAcceptanceTests(unittest.TestCase):
    def test_view_and_record_match_command_for_each_alternative(self):
        data = {"after": [2, 0, 3, None, 1, 4], "before": [1, 1, 1, 2, 1, None]}
        command = DataSignedRankTestCommand(lambda _: data)
        for alternative in ("two-sided", "less", "greater"):
            with self.subTest(alternative=alternative):
                expected = command.execute(
                    "sample", "after", "before", alternative=alternative, alpha=0.1
                )
                page = SignedRankPage.__new__(SignedRankPage)
                page._command_factory = lambda _: command
                page.data = Mock()
                page.data.get.return_value = json.dumps(data)
                for name, value in (
                    ("dataset_id", "sample"),
                    ("first", "after"),
                    ("second", "before"),
                    ("alpha", "0.1"),
                    ("alternative", alternative),
                    ("include_history", True),
                ):
                    variable = Mock()
                    variable.get.return_value = value
                    setattr(page, name, variable)
                page.output = Mock()
                page.run()
                text = page.output.configure.call_args.kwargs["text"]
                test = expected.test
                self.assertIn(
                    f"n={test.n}, zeros={test.zeros}, missing pairs={expected.missing_count}",
                    text,
                )
                self.assertIn(
                    f"Positive rank={test.positive_rank!r}, negative rank={test.negative_rank!r}",
                    text,
                )
                self.assertIn(
                    f"Alternative={alternative}, alpha={test.alpha!r}, p={test.p_value!r}",
                    text,
                )
                self.assertEqual(page.history_record["test"], asdict(test))
                self.assertEqual(
                    page.history_record["missing_count"], expected.missing_count
                )
                self.assertEqual(
                    (test.n, test.zeros, expected.missing_count), (3, 1, 2)
                )
                process = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "math_sim.signed_rank_test_cli",
                        "sample",
                        "after",
                        "before",
                        "--alternative",
                        alternative,
                        "--alpha",
                        "0.1",
                        "--include-history",
                    ],
                    input=json.dumps(data),
                    text=True,
                    capture_output=True,
                    check=True,
                )
                cli = json.loads(process.stdout)
                self.assertEqual(cli["result"], asdict(expected))
                self.assertEqual(cli["history"], page.history_record)
