"""Tests for explicit signed-rank history recording."""

import json
import unittest
from dataclasses import asdict

from math_sim.application.data_signed_rank_test import DataSignedRankTestCommand
from math_sim.application.signed_rank_history import SignedRankHistoryCommand


# {
#   責務: [SignedRankHistoryTests: 検定履歴の保存契約を確認する],
#   フィールド: [],
# }
class SignedRankHistoryTests(unittest.TestCase):
    # {
    #   責務: [test_records_result: 条件と結果を履歴に保存する],
    #   処理: [1: 結果とJSON履歴を比較する],
    #   引数: [], 戻り値: [],
    # }
    def test_records_result(self):
        command = DataSignedRankTestCommand(
            lambda _: {"a": [2, None, 4], "b": [1, 2, 1]}
        )
        records = []
        result = SignedRankHistoryCommand(command, records.append).execute(
            "sample", "a", "b", alternative="greater", alpha=0.1
        )
        record = json.loads(json.dumps(records[0], allow_nan=False))
        self.assertEqual(
            record,
            {
                "method": "paired-signed-rank",
                "dataset_id": "sample",
                "first": "a",
                "second": "b",
                "version": result.version,
                "missing_count": 1,
                "test": asdict(result.test),
            },
        )

    # {
    #   責務: [test_failure_does_not_record: 失敗時の保存を防ぐ],
    #   処理: [1: 無効な入力で履歴が空と確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_failure_does_not_record(self):
        records = []
        command = DataSignedRankTestCommand(lambda _: {"a": [1], "b": [1]})
        with self.assertRaises(ValueError):
            SignedRankHistoryCommand(command, records.append).execute(
                "sample", "a", "b"
            )
        self.assertEqual(records, [])

    # {
    #   責務: [test_storage_failure: 保存失敗を呼出側へ返す],
    #   処理: [1: 保存例外の伝播を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_storage_failure(self):
        def fail(_):
            raise OSError("storage unavailable")

        command = DataSignedRankTestCommand(lambda _: {"a": [2], "b": [1]})
        with self.assertRaisesRegex(OSError, "storage unavailable"):
            SignedRankHistoryCommand(command, fail).execute("sample", "a", "b")
