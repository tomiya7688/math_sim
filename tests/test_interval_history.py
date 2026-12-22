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
