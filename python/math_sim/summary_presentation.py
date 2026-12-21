"""Display data for numeric summaries."""

from dataclasses import dataclass

from math_sim.statistics.metadata import DatasetSummary


# {
#   責務: [SummaryPresentation: 統計表示に必要な情報を保持する],
#   フィールド: [dataset_id: データ識別子, column: 列名, points: 平均と中央値, details: 研究表示の条件]
# }
@dataclass(frozen=True)
class SummaryPresentation:
    dataset_id: str
    column: str
    points: tuple[tuple[str, float], ...]
    details: tuple[tuple[str, str], ...]


# {
#   責務: [present_summary: 数値要約を表示用に変換する],
#   処理: [1: 定義済みの代表値を抽出する, 2: 出所と分散方式を付ける],
#   引数: [result: 出所付き数値要約],
#   戻り値: [表示用情報]
# }
def present_summary(result: DatasetSummary) -> SummaryPresentation:
    summary = result.summary
    metadata = result.metadata
    points = tuple(
        (label, value)
        for label, value in (("mean", summary.mean), ("median", summary.median))
        if value is not None
    )
    details = (
        ("variance_method", metadata.variance_method),
        ("valid_count", str(metadata.valid_count)),
        ("missing_count", str(metadata.missing_count)),
    )
    return SummaryPresentation(metadata.dataset_id, metadata.column, points, details)
