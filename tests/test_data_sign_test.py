import json
import subprocess
import sys
import unittest

from math_sim.application.data_sign_test import DataSignTestCommand


# {
#   責務: [DataSignTestTests: 対応列の符号検定と CLI を確認する]
# }
class DataSignTestTests(unittest.TestCase):
    # {
    #   責務: [test_pairs: 方向と欠損と同値を区別する],
    #   処理: [1: 対応列を検定する, 2: 符号と確率を確認する],
    #   引数: [], 戻り値: []
    # }
    def test_pairs(self):
        command = DataSignTestCommand(
            lambda _: {"a": [1e308, 2, 3, None, 5, 2], "b": [-1e308, 1, 3, 0, 6, 1]}
        )
        result = command.execute("data", "a", "b", alternative="greater")
        self.assertEqual(result.missing_count, 1)
        self.assertEqual(
            (result.test.positive, result.test.negative, result.test.ties), (3, 1, 1)
        )
        self.assertEqual(result.test.p_value, 5 / 16)
        reverse = command.execute("data", "b", "a", alternative="less")
        self.assertEqual(reverse.test.p_value, result.test.p_value)

    # {
    #   責務: [test_invalid: 不正な条件と対応を拒否する],
    #   処理: [1: 無効な入力を渡す, 2: 例外を確認する],
    #   引数: [], 戻り値: []
    # }
    def test_invalid(self):
        def forbidden(_):
            self.fail("Loader must not run")

        with self.assertRaises(ValueError):
            DataSignTestCommand(forbidden).execute("data", "a", "a")
        for data in (
            {"a": [1], "b": []},
            {"a": [1], "b": [1]},
            {"a": [float("inf")], "b": [None]},
        ):
            with self.assertRaises(ValueError):
                DataSignTestCommand(lambda _: data).execute("data", "a", "b")
        with self.assertRaises(TypeError):
            DataSignTestCommand(lambda _: {"a": [True], "b": [1]}).execute(
                "data", "a", "b"
            )

    # {
    #   責務: [test_cli: 標準入力とエラー出力を確認する],
    #   処理: [1: CLI を起動する, 2: JSON と終了コードを確認する],
    #   引数: [], 戻り値: []
    # }
    def test_cli(self):
        args = [
            sys.executable,
            "-m",
            "math_sim.sign_test_cli",
            "data",
            "a",
            "b",
            "--alternative",
            "greater",
        ]
        valid = subprocess.run(
            args,
            input='{"a":[2,3,null],"b":[1,2,4]}',
            text=True,
            capture_output=True,
            check=True,
        )
        result = json.loads(valid.stdout)
        self.assertEqual(result["missing_count"], 1)
        self.assertEqual(result["test"]["p_value"], 0.25)
        invalid = subprocess.run(
            args, input='{"a":[1],"b":[]}', text=True, capture_output=True
        )
        self.assertEqual(invalid.returncode, 1)
        self.assertEqual(invalid.stdout, "")
        self.assertTrue(invalid.stderr)
