"""Integration tests for dataset permutation testing and its JSON CLI."""

import json
import subprocess
import sys
import unittest

from math_sim.application.data_permutation_test import DataPermutationTestCommand


# {
#   責務: [DataPermutationTestTests: データセットとCLIの検定契約を確認する],
# }
class DataPermutationTestTests(unittest.TestCase):
    # {
    #   責務: [test_independent_columns: 欠損を列別に数え異なる標本数を許可する],
    #   処理: [1: コマンドを実行する, 2: 条件と結果を確認する],
    #   引数: [], 戻り値: []
    # }
    def test_independent_columns(self):
        loaded = []

        def loader(dataset_id):
            loaded.append(dataset_id)
            return {"a": [4, None, 6, 8], "b": [1, 2, None]}

        result = DataPermutationTestCommand(loader).execute(
            "dataset", "a", "b", alternative="greater", resamples=49, seed=42
        )
        self.assertEqual(loaded, ["dataset"])
        self.assertEqual(
            (result.dataset_id, result.first, result.second, result.version),
            ("dataset", "a", "b", "1"),
        )
        self.assertEqual((result.missing_first, result.missing_second), (1, 1))
        self.assertEqual(result.test["statistic"], 4.5)
        self.assertEqual(result.test["alternative"], "greater")
        self.assertEqual(result.test["seed"], 42)

    # {
    #   責務: [test_invalid: 不正な列名と標本を拒否する],
    #   処理: [1: 名前を検証する, 2: 空標本と欠損を検証する],
    #   引数: [], 戻り値: []
    # }
    def test_invalid(self):
        command = DataPermutationTestCommand(lambda _: {"a": [None], "b": [1]})
        for dataset, first, second in (
            ("", "a", "b"),
            ("data", "a", "a"),
            ("data", " ", "b"),
        ):
            with (
                self.subTest(names=(dataset, first, second)),
                self.assertRaises(ValueError),
            ):
                command.execute(dataset, first, second)
        with self.assertRaises(ValueError):
            command.execute("data", "a", "b")
        with self.assertRaises(KeyError):
            command.execute("data", "a", "missing")

    # {
    #   責務: [test_cli: JSON出力と失敗時の終了コードを確認する],
    #   処理: [1: CLIを実行する, 2: 結果とエラーを確認する],
    #   引数: [], 戻り値: []
    # }
    def test_cli(self):
        args = [
            sys.executable,
            "-m",
            "math_sim.permutation_test_cli",
            "data",
            "a",
            "b",
            "--alternative",
            "greater",
            "--resamples",
            "49",
            "--seed",
            "42",
        ]
        valid = subprocess.run(
            args,
            input='{"a":[4,null,6,8],"b":[1,2,null]}',
            text=True,
            capture_output=True,
            check=True,
        )
        result = json.loads(valid.stdout)
        self.assertEqual((result["missing_first"], result["missing_second"]), (1, 1))
        self.assertEqual(result["test"]["statistic"], 4.5)
        self.assertEqual(result["test"]["seed"], 42)
        for payload in ('{"a":[1],"b":[]}', "[]", "{invalid", '{"a":[true],"b":[1]}'):
            with self.subTest(payload=payload):
                invalid = subprocess.run(
                    args, input=payload, text=True, capture_output=True
                )
                self.assertEqual(invalid.returncode, 1)
                self.assertEqual(invalid.stdout, "")
                self.assertTrue(invalid.stderr)
