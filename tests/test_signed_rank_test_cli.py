"""Exercise the signed-rank JSON CLI and its error contract."""

import json
import subprocess
import sys
import unittest
from dataclasses import asdict

from math_sim.application.data_signed_rank_test import DataSignedRankTestCommand


class SignedRankCliTests(unittest.TestCase):
    def run_cli(self, payload, *options):
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "math_sim.signed_rank_test_cli",
                "sample",
                "after",
                "before",
                *options,
            ],
            input=payload,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_result_and_optional_history(self):
        data = {"after": [2, 0, 3, None, 1, 4], "before": [1, 1, 1, 2, 1, None]}
        expected = DataSignedRankTestCommand(lambda _: data)
        for alternative in ("two-sided", "less", "greater"):
            for include_history in (False, True):
                with self.subTest(alternative=alternative, history=include_history):
                    options = ["--alternative", alternative, "--alpha", "0.1"]
                    if include_history:
                        options.append("--include-history")
                    process = self.run_cli(json.dumps(data), *options)
                    self.assertEqual(process.returncode, 0, process.stderr)
                    payload = json.loads(process.stdout)
                    if include_history:
                        history = payload["history"]
                        payload = payload["result"]
                        self.assertEqual(history["test"], payload["test"])
                        self.assertEqual(
                            history["missing_count"], payload["missing_count"]
                        )
                    self.assertEqual(
                        payload,
                        asdict(
                            expected.execute(
                                "sample",
                                "after",
                                "before",
                                alternative=alternative,
                                alpha=0.1,
                            )
                        ),
                    )

    def test_invalid_input_has_no_result(self):
        for payload in (
            "{invalid",
            "[]",
            '{"after":[1],"before":[]}',
            '{"after":[true],"before":[1]}',
            '{"after":[1],"before":[1]}',
            '{"after":[1]}',
        ):
            with self.subTest(payload=payload):
                process = self.run_cli(payload, "--include-history")
                self.assertEqual(process.returncode, 1)
                self.assertEqual(process.stdout, "")
                self.assertTrue(process.stderr)
        process = self.run_cli('{"after":[2],"before":[1]}', "--alpha", "1")
        self.assertEqual(process.returncode, 1)
        self.assertEqual(process.stdout, "")
