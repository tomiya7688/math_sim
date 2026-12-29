"""Integration tests for named Holm comparisons through the JSON CLI."""

import json
import subprocess
import sys
import unittest

from math_sim.application.data_holm_adjustment import DataHolmAdjustmentCommand


class HolmCliTests(unittest.TestCase):
    def test_cli_matches_application(self):
        from dataclasses import asdict

        comparisons = [["second", 0.04], ["first", 0.01], ["third", 0.03]]
        result = DataHolmAdjustmentCommand().execute(
            "experiment", comparisons, alpha=0.1
        )
        process = subprocess.run(
            [
                sys.executable,
                "-m",
                "math_sim.holm_adjustment_cli",
                "experiment",
                "--alpha",
                "0.1",
            ],
            input=json.dumps(comparisons),
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(
            json.loads(process.stdout), json.loads(json.dumps(asdict(result)))
        )
        self.assertEqual(result.family_name, "experiment")

    def test_invalid_input_reports_error(self):
        for payload in ("{", '[["x", 1.1]]', '[["x", 0.1], ["x", 0.2]]'):
            with self.subTest(payload=payload):
                process = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "math_sim.holm_adjustment_cli",
                        "experiment",
                    ],
                    check=False,
                    input=payload,
                    text=True,
                    capture_output=True,
                )
                self.assertNotEqual(process.returncode, 0)
                self.assertTrue(process.stderr)


if __name__ == "__main__":
    unittest.main()
