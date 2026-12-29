"""Apply the independent permutation test to two dataset columns."""

from dataclasses import dataclass

from math_sim.statistics.descriptive import _collect
from math_sim.statistics.permutation_test import independent_permutation_test


# {
#   責務: [DatasetPermutationTest: 独立二標本検定の条件と結果を保持する],
#   フィールド: [dataset_id: データ識別子, first: 第1列, second: 第2列, version: 契約版, missing_first: 第1列欠損数, missing_second: 第2列欠損数, test: 検定結果],
# }
@dataclass(frozen=True)
class DatasetPermutationTest:
    dataset_id: str
    first: str
    second: str
    version: str
    missing_first: int
    missing_second: int
    test: dict


# {
#   責務: [DataPermutationTestCommand: 許可された二列に独立標本検定を適用する],
#   フィールド: [_loader: 許可されたデータ取得関数]
# }
class DataPermutationTestCommand:
    # {
    #   責務: [__init__: データ取得関数を保持する],
    #   処理: [1: 取得関数を保存する],
    #   引数: [dataset_loader: データ取得関数],
    #   戻り値: []
    # }
    def __init__(self, dataset_loader):
        self._loader = dataset_loader

    # {
    #   責務: [execute: 各列の欠損を除いて検定を実行する],
    #   処理: [1: 列名を検証する, 2: 有効値を集めて検定する],
    #   引数: [dataset_id: データ識別子, first: 第1列, second: 第2列, alternative: 対立仮説, resamples: 回数, seed: 乱数種],
    #   戻り値: [入力条件と検定結果]
    # }
    def execute(
        self,
        dataset_id,
        first,
        second,
        *,
        alternative="two-sided",
        resamples=999,
        seed=0,
    ):
        if any(
            not isinstance(s, str) or not s.strip() for s in (dataset_id, first, second)
        ):
            raise ValueError("Dataset and column names must be nonempty")
        if first == second:
            raise ValueError("Columns must be distinct")
        data = self._loader(dataset_id)
        left, missing_left = _collect(data[first])
        right, missing_right = _collect(data[second])
        result = independent_permutation_test(
            left, right, alternative=alternative, resamples=resamples, seed=seed
        )
        return DatasetPermutationTest(
            dataset_id, first, second, "1", missing_left, missing_right, result
        )
