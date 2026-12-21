"""Application command for local numeric dataset summaries."""

from collections.abc import Callable, Iterable, Sequence

from math_sim.statistics.metadata import DatasetSummary, describe_dataset_column


# {
#   責務: [DataDescribeCommand: 許可されたローカルデータの要約を実行する],
#   フィールド: [_loader: 呼出側が許可したデータ取得関数]
# }
class DataDescribeCommand:
    # {
    #   責務: [__init__: データ取得関数を保持する],
    #   処理: [1: 取得関数を保存する],
    #   引数: [dataset_loader: 呼出側のデータ取得関数],
    #   戻り値: []
    # }
    def __init__(
        self, dataset_loader: Callable[[str], dict[str, Iterable[float | None]]]
    ):
        self._loader = dataset_loader

    # {
    #   責務: [execute: 指定列の数値要約を返す],
    #   処理: [1: 条件を検証する, 2: 許可された取得関数を呼ぶ, 3: 各列を集計する],
    #   引数: [dataset_id: データ識別子, columns: 対象列, groupby: 未対応の群指定, missing_policy: 欠損処理方式],
    #   戻り値: [列名ごとの出所付き要約]
    # }
    def execute(
        self,
        dataset_id: str,
        columns: Sequence[str],
        *,
        groupby: str | None = None,
        missing_policy: str = "omit",
    ) -> dict[str, DatasetSummary]:
        if not isinstance(dataset_id, str) or not dataset_id.strip():
            raise ValueError("Dataset ID must be nonempty")
        if groupby is not None or missing_policy != "omit":
            raise ValueError("Only ungrouped summaries with omit policy are supported")
        if (
            isinstance(columns, str)
            or not columns
            or any(
                not isinstance(column, str) or not column.strip() for column in columns
            )
        ):
            raise ValueError("Columns must be a nonempty sequence of names")
        if len(set(columns)) != len(columns):
            raise ValueError("Duplicate columns")
        dataset = self._loader(dataset_id)
        return {
            column: describe_dataset_column(dataset_id, column, dataset[column])
            for column in columns
        }
