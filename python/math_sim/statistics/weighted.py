"""Weighted numerical summaries."""

import math
from collections.abc import Iterable
from dataclasses import dataclass
from fractions import Fraction


# {
#   責務: [WeightedMean: 重み付き平均と除外件数を保持する],
#   フィールド: [count: 全件数, valid_count: 有効件数, missing_count: 欠損件数, mean: 加重平均]
# }
@dataclass(frozen=True)
class WeightedMean:
    count: int
    valid_count: int
    missing_count: int
    mean: float | None


# {
#   責務: [weighted_mean: 非負の重みで数値の平均を計算する],
#   処理: [1: 入力を検証する, 2: 重みを正規化して平均を求める],
#   引数: [pairs: 値と重みの組],
#   戻り値: [重み付き平均と件数]
# }
def weighted_mean(pairs: Iterable[tuple[float | None, float | None]]) -> WeightedMean:
    values = []
    count = missing = 0
    for value, weight in pairs:
        count += 1
        for item in (value, weight):
            if item is not None and (
                isinstance(item, bool) or not isinstance(item, (int, float))
            ):
                raise TypeError("Expected numeric values and weights")
            if isinstance(item, float) and math.isinf(item):
                raise ValueError("Infinite values and weights are not supported")
        if weight is not None and weight < 0:
            raise ValueError("Weights must be nonnegative")
        if (
            value is None
            or weight is None
            or isinstance(value, float)
            and math.isnan(value)
            or isinstance(weight, float)
            and math.isnan(weight)
        ):
            missing += 1
        else:
            values.append((value, weight))
    total = sum((Fraction(weight) for _, weight in values), Fraction())
    if not total:
        return WeightedMean(count, len(values), missing, None)
    numerator = sum(
        (Fraction(value) * Fraction(weight) for value, weight in values), Fraction()
    )
    return WeightedMean(count, len(values), missing, float(numerator / total))
