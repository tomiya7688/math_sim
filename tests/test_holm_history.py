"""Tests for caller-controlled Holm history and CLI parity."""

import json
import subprocess
import sys
import unittest
from dataclasses import asdict

from math_sim.application.data_holm_adjustment import DataHolmAdjustmentCommand
from math_sim.application.holm_history import HolmHistoryCommand


# {
#   責務: [HolmHistoryTests: Verify history recording],
#   フィールド: [],
# }
class HolmHistoryTests(unittest.TestCase):
    # {
    #   責務: [setUp: Prepare command and records],
    #   処理: [1: Initialize dependencies],
    #   引数: [], 戻り値: [],
    # }
    def setUp(self):
        self.command = DataHolmAdjustmentCommand()
        self.records = []
        self.history = HolmHistoryCommand(self.command, self.records.append)
        self.pairs = [["A", 0.01], ["B", 0.04]]

    # {
    #   責務: [test_records_result: Verify JSON history],
    #   処理: [1: Compare result and record],
    #   引数: [], 戻り値: [],
    # }
    def test_records_result(self):
        result = self.history.execute("family", self.pairs, alpha=0.1)
        self.assertEqual(result, self.command.execute("family", self.pairs, alpha=0.1))
        self.assertEqual(len(self.records), 1)
        record = json.loads(json.dumps(self.records[0], allow_nan=False))
        expected = json.loads(json.dumps(asdict(result.adjustment), allow_nan=False))
        self.assertEqual(record["method"], "holm")
        self.assertEqual(record["family_name"], result.family_name)
        self.assertEqual(record["version"], result.version)
        self.assertEqual(record["adjustment"], expected)

    # {
    #   責務: [test_invalid_input_does_not_record: Verify failed calculation],
    #   処理: [1: Check error and empty records],
    #   引数: [], 戻り値: [],
    # }
    def test_invalid_input_does_not_record(self):
        with self.assertRaises(ValueError):
            self.history.execute("family", [["A", 2]])
        self.assertEqual(self.records, [])

    # {
    #   責務: [test_storage_failure_propagates: Verify storage failure],
    #   処理: [1: Check exception propagation],
    #   引数: [], 戻り値: [],
    # }
    def test_storage_failure_propagates(self):
        def fail(_):
            raise OSError("storage unavailable")

        history = HolmHistoryCommand(self.command, fail)
        with self.assertRaisesRegex(OSError, "storage unavailable"):
            history.execute("family", self.pairs)

    # {
    #   責務: [test_cli_history_is_opt_in: Verify CLI opt-in],
    #   処理: [1: Compare outputs, 2: Check invalid input],
    #   引数: [], 戻り値: [],
    # }
    def test_cli_history_is_opt_in(self):
        args = [sys.executable, "-m", "math_sim.holm_adjustment_cli", "family"]
        data = json.dumps(self.pairs)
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
        payload = json.loads(recorded.stdout)
        self.assertEqual(payload["result"], json.loads(plain.stdout))
        self.assertEqual(
            payload["history"]["adjustment"], payload["result"]["adjustment"]
        )
        self.assertEqual(payload["history"]["version"], payload["result"]["version"])
        invalid = subprocess.run(
            args + ["--include-history"],
            input='[["A", 2]]',
            text=True,
            capture_output=True,
        )
        self.assertEqual(invalid.returncode, 1)
        self.assertEqual(invalid.stdout, "")
        self.assertTrue(invalid.stderr)
