"""Application command for two-column confidence intervals."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from math_sim.statistics.independent_interval import (
    IndependentInterval,
    independent_confidence_interval,
)
from math_sim.statistics.mean_interval import MeanInterval
from math_sim.statistics.paired_interval import paired_confidence_interval


# {
#   責務: [DatasetInterval: 区間と計算条件を保持する],
#   フィールド: [dataset_id: データ識別子, first: 第1列, second: 第2列, mode: 標本方式, version: 計算契約版, interval: 計算結果]
# }
@dataclass(frozen=True)
class DatasetInterval:
    dataset_id: str
    first: str
    second: str
    mode: str
    version: str
    interval: MeanInterval | IndependentInterval


# {
#   責務: [DataIntervalCommand: 許可されたデータ列の信頼区間を計算する],
#   フィールド: [_loader: 呼出側が許可したデータ取得関数]
# }
class DataIntervalCommand:
    """Compute first minus second in both modes."""

    # {
    #   責務: [__init__: データ取得関数を保持する],
    #   処理: [1: 取得関数を保存する],
    #   引数: [dataset_loader: 許可されたデータ取得関数],
    #   戻り値: []
    # }
    def __init__(
        self, dataset_loader: Callable[[str], dict[str, Iterable[float | None]]]
    ):
        self._loader = dataset_loader

    # {
    #   責務: [execute: 指定した二列の両側信頼区間を返す],
    #   処理: [1: 引数を検証する, 2: データを取得する, 3: 指定方式で計算する],
    #   引数: [dataset_id: データ識別子, first: 第1列, second: 第2列, mode: paired または independent, confidence: 信頼係数],
    #   戻り値: [信頼区間と標本条件]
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
        if any(
            not isinstance(s, str) or not s.strip() for s in (dataset_id, first, second)
        ):
            raise ValueError("Dataset and column names must be nonempty")
        if first == second:
            raise ValueError("Columns must be distinct")
        if mode not in ("paired", "independent"):
            raise ValueError("Mode must be paired or independent")
        data = self._loader(dataset_id)
        if mode == "paired":
            interval = paired_confidence_interval(
                data[second], data[first], confidence=confidence
            )
        else:
            interval = independent_confidence_interval(
                data[first], data[second], confidence=confidence
            )
        return DatasetInterval(dataset_id, first, second, mode, "1", interval)
