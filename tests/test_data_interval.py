import unittest

from math_sim.application.data_interval import DataIntervalCommand


# {
#   責務: [DataIntervalTests: アプリケーションの区間計算を確認する]
# }
class DataIntervalTests(unittest.TestCase):
    # {
    #   責務: [test_paired: 欠損のある対応標本を行単位で処理する],
    #   処理: [1: コマンドを実行する, 2: 差と欠損数を確認する],
    #   引数: [], 戻り値: []
    # }
    def test_paired(self):
        command = DataIntervalCommand(
            lambda _: {"a": [1, None, 3, 4], "b": [2, 8, 5, 7]}
        )
        result = command.execute("data", "a", "b", mode="paired")
        self.assertEqual(result.interval.mean, -2)
        self.assertEqual(result.interval.missing_count, 1)

    # {
    #   責務: [test_independent: 独立標本の平均差を確認する],
    #   処理: [1: コマンドを実行する, 2: 平均差を確認する],
    #   引数: [], 戻り値: []
    # }
    def test_independent(self):
        command = DataIntervalCommand(lambda _: {"a": [1, 3], "b": [4, 6, 8]})
        result = command.execute("data", "a", "b", mode="independent")
        self.assertEqual(result.interval.difference, -4)

    # {
    #   責務: [test_invalid: 無効な条件では取得を行わない],
    #   処理: [1: 不正な列と方式を指定する, 2: 例外を確認する],
    #   引数: [], 戻り値: []
    # }
    def test_invalid(self):
        def forbidden(_):
            self.fail("Loader must not run")

        command = DataIntervalCommand(forbidden)
        with self.assertRaises(ValueError):
            command.execute("data", "a", "a", mode="paired")
        with self.assertRaises(ValueError):
            command.execute("data", "a", "b", mode="unknown")

    # {
    #   責務: [test_cli: 標準入力からの CLI 出力とエラーを確認する],
    #   処理: [1: CLI を起動する, 2: 終了コードと JSON を確認する],
    #   引数: [], 戻り値: []
    # }
    def test_cli(self):
        import json
        import subprocess
        import sys

        args = [
            sys.executable,
            "-m",
            "math_sim.interval_cli",
            "data",
            "a",
            "b",
            "--mode",
            "paired",
        ]
        valid = subprocess.run(
            args,
            input='{"a":[1,2,3],"b":[2,4,6]}',
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(json.loads(valid.stdout)["interval"]["mean"], -2)
        invalid = subprocess.run(
            args, input='{"a":[1],"b":[]}', text=True, capture_output=True
        )
        self.assertEqual(invalid.returncode, 1)
        self.assertEqual(invalid.stdout, "")
        self.assertTrue(invalid.stderr)
