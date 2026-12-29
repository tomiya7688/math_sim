"""Apply an exact signed-rank test to paired dataset columns."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from fractions import Fraction

from math_sim.statistics.descriptive import _collect
from math_sim.statistics.signed_rank_test import SignedRankTest, signed_rank_test


# {
#   責務: [DatasetSignedRankTest: 符号順位検定の入力条件と結果を保持する],
#   フィールド: [dataset_id: データ識別子, first: 第1列, second: 第2列, version: 契約版, missing_count: 欠損ペア数, test: 検定結果]
# }
@dataclass(frozen=True)
class DatasetSignedRankTest:
    dataset_id: str
    first: str
    second: str
    version: str
    missing_count: int
    test: SignedRankTest


# {
#   責務: [DataSignedRankTestCommand: 許可された対応列を検定する],
#   フィールド: [_loader: 呼出側が許可した取得関数]
# }
class DataSignedRankTestCommand:
    """Test first minus second, excluding incomplete pairs."""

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
    #   責務: [execute: 対応する二列の符号順位を検定する],
    #   処理: [1: 条件と対応を確認する, 2: 差を正確に計算して検定する],
    #   引数: [dataset_id: データ識別子, first: 第1列, second: 第2列, alternative: 対立仮説, alpha: 有意水準],
    #   戻り値: [入力条件と検定結果]
    # }
    def execute(
        self,
        dataset_id: str,
        first: str,
        second: str,
        *,
        alternative: str = "two-sided",
        alpha: float = 0.05,
    ) -> DatasetSignedRankTest:
        if any(
            not isinstance(s, str) or not s.strip() for s in (dataset_id, first, second)
        ):
            raise ValueError("Dataset and column names must be nonempty")
        if first == second:
            raise ValueError("Columns must be distinct")
        data = self._loader(dataset_id)
        left, right = list(data[first]), list(data[second])
        if len(left) != len(right):
            raise ValueError("Paired series must have equal lengths")
        differences = []
        missing = 0
        for a, b in zip(left, right):
            av, am = _collect([a])
            bv, bm = _collect([b])
            if am or bm:
                missing += 1
            else:
                differences.append(Fraction(av[0]) - Fraction(bv[0]))
        result = signed_rank_test(differences, alternative, alpha)
        return DatasetSignedRankTest(dataset_id, first, second, "1", missing, result)
