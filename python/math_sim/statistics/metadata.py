"""Provenance for numeric summaries."""

from dataclasses import dataclass
from collections.abc import Iterable

from .descriptive import NumericSummary, describe_numeric


# {
#   責務: [SummaryMetadata: 統計結果の出所と条件を保持する],
#   フィールド: [dataset_id: データ識別子, column: 列名, variance_method: 分散方式, valid_count: 有効件数, missing_count: 欠損件数]
# }
@dataclass(frozen=True)
class SummaryMetadata:
    dataset_id: str
    column: str
    variance_method: str
    valid_count: int
    missing_count: int


# {
#   責務: [DatasetSummary: 数値要約と出所を保持する],
#   フィールド: [summary: 数値要約, metadata: 出所情報]
# }
@dataclass(frozen=True)
class DatasetSummary:
    summary: NumericSummary
    metadata: SummaryMetadata


# {
#   責務: [describe_dataset_column: 列の要約と出所を返す],
#   処理: [1: 識別子と方式を検証する, 2: 数値列を集計する, 3: 出所を付与する],
#   引数: [dataset_id: データ識別子, column: 列名, values: 数値列, sample: 標本分散を使うか],
#   戻り値: [数値要約と出所]
# }
def describe_dataset_column(
    dataset_id: str,
    column: str,
    values: Iterable[float | None],
    *,
    sample: bool = False,
) -> DatasetSummary:
    if (
        not isinstance(dataset_id, str)
        or not isinstance(column, str)
        or not isinstance(sample, bool)
    ):
        raise TypeError("Dataset ID and column must be strings and sample must be bool")
    if not dataset_id.strip() or not column.strip():
        raise ValueError("Dataset ID and column must be nonempty")
    summary = describe_numeric(values, sample=sample)
    return DatasetSummary(
        summary,
        SummaryMetadata(
            dataset_id,
            column,
            "sample" if sample else "population",
            summary.valid_count,
            summary.missing_count,
        ),
    )
