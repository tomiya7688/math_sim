"""Explicit, caller-controlled recording of paired signed-rank tests."""

from collections.abc import Callable
from dataclasses import asdict

from math_sim.application.data_signed_rank_test import (
    DatasetSignedRankTest,
    DataSignedRankTestCommand,
)


# {
#   責務: [signed_rank_history_record: 検定結果を履歴辞書に変換する],
#   処理: [1: 条件と結果を取り出す],
#   引数: [result: 符号順位検定結果],
#   戻り値: [観測値を含まない履歴],
# }
def signed_rank_history_record(result: DatasetSignedRankTest) -> dict[str, object]:
    return {
        "method": "paired-signed-rank",
        "dataset_id": result.dataset_id,
        "first": result.first,
        "second": result.second,
        "version": result.version,
        "missing_count": result.missing_count,
        "test": asdict(result.test),
    }


# {
#   責務: [SignedRankHistoryCommand: 成功した検定を指定により記録する],
#   フィールド: [command: 検定コマンド, append: 履歴保存関数],
# }
class SignedRankHistoryCommand:
    # {
    #   責務: [__init__: 検定と保存の依存を受け取る],
    #   処理: [1: 依存を保持する],
    #   引数: [command: 検定コマンド, append: 履歴保存関数],
    #   戻り値: [],
    # }
    def __init__(
        self,
        command: DataSignedRankTestCommand,
        append: Callable[[dict[str, object]], None],
    ) -> None:
        self._command = command
        self._append = append

    # {
    #   責務: [execute: 検定成功後に履歴を保存する],
    #   処理: [1: 検定する, 2: 履歴を保存して結果を返す],
    #   引数: [dataset_id: データ識別子, first: 第1列, second: 第2列, alternative: 対立仮説, alpha: 有意水準],
    #   戻り値: [検定結果],
    # }
    def execute(
        self, dataset_id, first, second, *, alternative="two-sided", alpha=0.05
    ) -> DatasetSignedRankTest:
        result = self._command.execute(
            dataset_id, first, second, alternative=alternative, alpha=alpha
        )
        self._append(signed_rank_history_record(result))
        return result
