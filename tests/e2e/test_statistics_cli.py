"""Exercise the describe CLI as a separate process against reference statistics."""

import json
import os
import statistics
import subprocess
import sys
import unittest
from pathlib import Path


class StatisticsCliE2eTests(unittest.TestCase):
    def run_cli(self, payload, *options):
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "math_sim.describe_cli",
                "school",
                "score",
                *options,
            ],
            env={
                **os.environ,
                "PYTHONPATH": os.pathsep.join(
                    filter(
                        None,
                        [
                            str(Path(__file__).resolve().parents[2] / "python"),
                            os.environ.get("PYTHONPATH"),
                        ],
                    )
                ),
            },
            input=payload,
            text=True,
            capture_output=True,
            timeout=15,
            check=False,
        )

    def test_grouped_missing_values(self):
        payload = json.dumps({"score": [1, 3, None, 9], "class": ["A", "A", "B", "B"]})
        result = self.run_cli(payload, "--groupby", "class")
        self.assertEqual(result.returncode, 0, result.stderr)
        groups = json.loads(result.stdout)["score"]["groups"]
        self.assertEqual(groups[0]["summary"]["mean"], statistics.mean([1, 3]))
        self.assertEqual(groups[1]["summary"]["mean"], 9)
        self.assertEqual(groups[1]["summary"]["missing_count"], 1)
        self.assertEqual(
            result.stdout, self.run_cli(payload, "--groupby", "class").stdout
        )

    def test_invalid_input_does_not_emit_data(self):
        for payload in (
            "{",
            '{"score":[1],"class":[]}',
            '{"score":["invalid"],"class":["A"]}',
        ):
            with self.subTest(payload=payload):
                result = self.run_cli(payload, "--groupby", "class")
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr)


if __name__ == "__main__":
    unittest.main()
