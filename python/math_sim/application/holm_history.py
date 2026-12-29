"""Explicit, caller-controlled recording of Holm adjustments."""

from collections.abc import Callable
from dataclasses import asdict

from math_sim.application.data_holm_adjustment import (
    DataHolmAdjustmentCommand,
    HolmAdjustmentResult,
)


# {
#   責務: [holm_history_record: 補正条件と結果を履歴辞書に変換する],
#   処理: [1: 比較族と補正結果を取り出す],
#   引数: [result: Holm補正結果],
#   戻り値: [履歴辞書],
# }
def holm_history_record(result: HolmAdjustmentResult) -> dict[str, object]:
    adjustment = asdict(result.adjustment)
    adjustment["comparisons"] = list(adjustment["comparisons"])
    return {
        "method": "holm",
        "family_name": result.family_name,
        "version": result.version,
        "adjustment": adjustment,
    }


# {
#   責務: [HolmHistoryCommand: 成功した補正を呼出側の指定で記録する],
#   フィールド: [command: 補正コマンド, append: 履歴保存関数],
# }
class HolmHistoryCommand:
    # {
    #   責務: [__init__: 補正と保存の依存を受け取る],
    #   処理: [1: 依存を保持する],
    #   引数: [command: 補正コマンド, append: 履歴保存関数],
    #   戻り値: [],
    # }
    def __init__(
        self,
        command: DataHolmAdjustmentCommand,
        append: Callable[[dict[str, object]], None],
    ) -> None:
        self._command = command
        self._append = append

    # {
    #   責務: [execute: 補正成功後に履歴を保存する],
    #   処理: [1: 補正する, 2: 履歴を保存して結果を返す],
    #   引数: [family_name: 比較族名, comparisons: 比較名とp値, alpha: 有意水準],
    #   戻り値: [補正結果],
    # }
    def execute(self, family_name, comparisons, *, alpha=0.05) -> HolmAdjustmentResult:
        result = self._command.execute(family_name, comparisons, alpha=alpha)
        self._append(holm_history_record(result))
        return result
