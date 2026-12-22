"""Explicit, caller-controlled recording of interval analyses."""

from collections.abc import Callable
from dataclasses import asdict

from math_sim.application.data_interval import DataIntervalCommand, DatasetInterval


# {
#   責務: [interval_history_record: 区間結果を履歴用の辞書に変換する],
#   処理: [1: 計算条件と結果を取り出す],
#   引数: [result: 区間結果],
#   戻り値: [元データの観測値を含まない履歴]
# }
def interval_history_record(result: DatasetInterval) -> dict[str, object]:
    return {
        "dataset_id": result.dataset_id,
        "first": result.first,
        "second": result.second,
        "mode": result.mode,
        "version": result.version,
        "confidence": result.interval.confidence,
        "interval": asdict(result.interval),
    }


# {
#   責務: [IntervalHistoryCommand: 呼出側の指定により成功した区間計算を記録する],
#   フィールド: [command: 区間計算, append: 呼出側の履歴保存関数]
# }
class IntervalHistoryCommand:
    # {
    #   責務: [__init__: 計算と保存の依存を受け取る],
    #   処理: [1: 依存を保持する],
    #   引数: [command: 区間計算, append: 履歴保存関数],
    #   戻り値: []
    # }
    def __init__(
        self, command: DataIntervalCommand, append: Callable[[dict[str, object]], None]
    ) -> None:
        self._command = command
        self._append = append

    # {
    #   責務: [execute: 計算成功後に履歴を保存して結果を返す],
    #   処理: [1: 区間を計算する, 2: 履歴保存関数を呼ぶ],
    #   引数: [dataset_id: データ識別子, first: 第1列, second: 第2列, mode: 標本方式, confidence: 信頼係数],
    #   戻り値: [区間結果]
    # }
    def execute(
        self,
        dataset_id: str,
        first: str,
        second: str,
        *,
        mode: str,
        confidence: float = 0.95,
    ) -> DatasetInterval:
        result = self._command.execute(
            dataset_id, first, second, mode=mode, confidence=confidence
        )
        self._append(interval_history_record(result))
        return result
