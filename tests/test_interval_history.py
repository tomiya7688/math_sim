"""Tests for explicit interval history recording."""

import json
import unittest

from math_sim.application.data_interval import DataIntervalCommand
from math_sim.application.interval_history import IntervalHistoryCommand


class IntervalHistoryTests(unittest.TestCase):
    def setUp(self):
        self.command = DataIntervalCommand(lambda _: {"a": [2, 4, 6], "b": [1, 2, 3]})
        self.records = []
        self.history = IntervalHistoryCommand(self.command, self.records.append)

    def test_records_both_modes_without_samples(self):
        for mode in ("paired", "independent"):
            result = self.history.execute(
                "dataset", "a", "b", mode=mode, confidence=0.9
            )
            record = self.records[-1]
            self.assertEqual(record["mode"], mode)
            self.assertEqual(record["dataset_id"], "dataset")
            self.assertEqual((record["first"], record["second"]), ("a", "b"))
            self.assertEqual(record["version"], result.version)
            self.assertEqual(record["confidence"], 0.9)
            self.assertEqual(record["interval"]["lower"], result.interval.lower)
            json.dumps(record, allow_nan=False)

    def test_failed_calculation_does_not_record(self):
        with self.assertRaises(ValueError):
            self.history.execute("dataset", "a", "a", mode="paired")
        self.assertEqual(self.records, [])

    def test_storage_failure_propagates(self):
        def fail(_):
            raise OSError("storage unavailable")

        history = IntervalHistoryCommand(self.command, fail)
        with self.assertRaises(OSError):
            history.execute("dataset", "a", "b", mode="paired")

    # {
    #   責務: [test_cli_history_is_opt_in: CLI の履歴出力を確認する],
    #   処理: [1: 既定と履歴付きの結果を比較する, 2: 無効入力の失敗を確認する],
    #   引数: [], 戻り値: []
    # }
    def test_cli_history_is_opt_in(self):
        import subprocess
        import sys

        args = [
            sys.executable,
            "-m",
            "math_sim.interval_cli",
            "dataset",
            "a",
            "b",
            "--mode",
            "paired",
        ]
        data = '{"a":[2,4,6],"b":[1,2,3]}'
        plain = subprocess.run(
            args, input=data, text=True, capture_output=True, check=True
        )
        recorded = subprocess.run(
            args + ["--include-history"],
            input=data,
            text=True,
            capture_output=True,
            check=True,
        )
        result = json.loads(recorded.stdout)
        self.assertEqual(result["result"], json.loads(plain.stdout))
        self.assertEqual(result["history"]["interval"], result["result"]["interval"])
        self.assertEqual(result["history"]["version"], result["result"]["version"])
        invalid = subprocess.run(
            args + ["--include-history"],
            input='{"a":[],"b":[]}',
            text=True,
            capture_output=True,
        )
        self.assertEqual(invalid.returncode, 1)
        self.assertEqual(invalid.stdout, "")
