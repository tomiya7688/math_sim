"""Exact paired signed-rank test with tied absolute differences."""

from dataclasses import dataclass
from fractions import Fraction
from itertools import groupby
import math


# {
#   責務: [SignedRankTest: 符号順位検定の結果を保持する],
#   フィールド: [n: 有効差数, zeros: ゼロ差数, positive_rank: 正順位和, negative_rank: 負順位和, p_value: p値, alternative: 対立仮説, alpha: 有意水準],
# }
@dataclass(frozen=True)
class SignedRankTest:
    """Rank sums and exact conditional probability."""

    n: int
    zeros: int
    positive_rank: float
    negative_rank: float
    p_value: float
    alternative: str
    alpha: float


# {
#   責務: [signed_rank_test: 対応差の符号順位を正確に検定する],
#   処理: [1: 入力を検証しゼロ差を除く, 2: 同順位に平均順位を付ける, 3: 符号割当の分布を数える],
#   引数: [differences: 対応差, alternative: 対立仮説, alpha: 有意水準],
#   戻り値: [SignedRankTest: 検定結果]
# }
def signed_rank_test(
    differences, alternative: str = "two-sided", alpha: float = 0.05
) -> SignedRankTest:
    """Test symmetric paired differences, excluding zeros, with at most 50 nonzero pairs.

    Equal absolute values receive average ranks. The exact null distribution
    conditions on magnitudes and assumes independent, equally likely signs.
    """
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        raise TypeError("Alpha must be numeric")
    if not 0 < alpha < 1:
        raise ValueError("Alpha must be between zero and one")
    if alternative not in ("two-sided", "less", "greater"):
        raise ValueError("Unknown alternative")
    values = []
    zeros = 0
    for value in differences:
        if isinstance(value, bool) or not isinstance(value, (int, float, Fraction)):
            raise TypeError("Differences must be numeric")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("Differences must be finite")
        if value == 0:
            zeros += 1
        else:
            values.append(value)
            if len(values) > 50:
                raise ValueError("At most 50 nonzero differences are supported")
    if not values:
        raise ValueError("At least one nonzero difference is required")
    values.sort(key=abs)
    weights = []
    positive = 0
    index = 1
    for _, group in groupby(values, key=abs):
        tied = list(group)
        doubled_rank = 2 * index + len(tied) - 1
        weights.extend([doubled_rank] * len(tied))
        positive += doubled_rank * sum(value > 0 for value in tied)
        index += len(tied)
    counts = [0] * (sum(weights) + 1)
    counts[0] = 1
    limit = 0
    for weight in weights:
        for total in range(limit, -1, -1):
            counts[total + weight] += counts[total]
        limit += weight
    lower = sum(counts[: positive + 1])
    upper = sum(counts[positive:])
    tail = lower if alternative == "less" else upper
    if alternative == "two-sided":
        tail = min(1 << len(values), 2 * min(lower, upper))
    return SignedRankTest(
        len(values),
        zeros,
        positive / 2,
        (limit - positive) / 2,
        tail / (1 << len(values)),
        alternative,
        float(alpha),
    )
