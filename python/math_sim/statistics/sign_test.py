"""Exact paired sign test for independent, nonzero differences."""

from dataclasses import dataclass
import math

from .binomial_test import binomial_test


# {
#   責務: [SignTest: 符号検定の条件と結果を保持する],
#   フィールド: [positive: 正の差の数, negative: 負の差の数, ties: ゼロ差の数, n: 有効差数, statistic: 正の差の数, p_value: p値, alternative: 対立仮説, alpha: 有意水準],
# }
@dataclass(frozen=True)
class SignTest:
    """Exact sign-test result, excluding ties from the binomial count."""

    positive: int
    negative: int
    ties: int
    n: int
    statistic: int
    p_value: float
    alternative: str
    alpha: float


# {
#   責務: [sign_test: 対応差の符号を正確二項検定で評価する],
#   処理: [1: 入力と有意水準を検証する, 2: 符号を数え二項検定を行う],
#   引数: [differences: 対応差, alternative: 対立仮説, alpha: 有意水準],
#   戻り値: [SignTest: 検定結果]
# }
def sign_test(
    differences, alternative: str = "two-sided", alpha: float = 0.05
) -> SignTest:
    """Test whether positive and negative nonzero differences are equally likely.

    Zero differences are excluded. The caller supplies the direction of each
    difference. At most 1000 nonzero differences are supported.
    """
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        raise TypeError("Alpha must be numeric")
    if not 0 < alpha < 1:
        raise ValueError("Alpha must be between zero and one")
    if alternative not in ("two-sided", "less", "greater"):
        raise ValueError("Unknown alternative")
    positive = negative = ties = 0
    for value in differences:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("Differences must be numeric")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("Differences must be finite")
        if value > 0:
            positive += 1
        elif value < 0:
            negative += 1
        else:
            ties += 1
    n = positive + negative
    result = binomial_test(positive, n, 0.5, alternative)
    return SignTest(
        positive, negative, ties, n, positive, result.p_value, alternative, float(alpha)
    )
