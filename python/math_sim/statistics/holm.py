"""Holm step-down adjustment for a named family of p-values."""

import math
from dataclasses import dataclass


# {
#   責務: [HolmComparison: 個別比較の補正結果を保持する],
#   フィールド: [name: 比較名, raw_p_value: 元のp値, adjusted_p_value: 補正p値, reject: 帰無仮説の棄却判定],
# }
@dataclass(frozen=True)
class HolmComparison:
    """One comparison in the caller's original order."""

    name: str
    raw_p_value: float
    adjusted_p_value: float
    reject: bool


# {
#   責務: [HolmAdjustment: 比較群の補正結果を保持する],
#   フィールド: [comparisons: 入力順の比較結果, alpha: 有意水準],
# }
@dataclass(frozen=True)
class HolmAdjustment:
    """Holm-adjusted comparisons and the family-wise significance level."""

    comparisons: tuple[HolmComparison, ...]
    alpha: float


# {
#   責務: [holm_adjustment: 比較群のp値をHolm法で補正する],
#   処理: [1: 入力を検証する, 2: 昇順で累積最大値を計算する, 3: 入力順に結果を返す],
#   引数: [comparisons: 比較名とp値の組, alpha: 有意水準],
#   戻り値: [HolmAdjustment: 補正結果],
# }
def holm_adjustment(comparisons, alpha: float = 0.05) -> HolmAdjustment:
    """Adjust a nonempty family of unique (name, p-value) pairs.

    The returned comparisons retain input order. Reject when the adjusted
    p-value is at most alpha. Names must be nonblank strings.
    """
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        raise TypeError("Alpha must be numeric")
    if not 0 < alpha < 1:
        raise ValueError("Alpha must be between zero and one")

    pairs = []
    names = set()
    for comparison in comparisons:
        if not isinstance(comparison, (tuple, list)) or len(comparison) != 2:
            raise TypeError("Each comparison must be a (name, p-value) pair")
        name, p_value = comparison
        if not isinstance(name, str):
            raise TypeError("Comparison names must be strings")
        if not name.strip() or name in names:
            raise ValueError("Comparison names must be nonblank and unique")
        if isinstance(p_value, bool) or not isinstance(p_value, (int, float)):
            raise TypeError("P-values must be numeric")
        if not 0 <= p_value <= 1 or not math.isfinite(p_value):
            raise ValueError("P-values must be finite and between zero and one")
        names.add(name)
        pairs.append((name, float(p_value)))
    if not pairs:
        raise ValueError("At least one comparison is required")

    adjusted = [0.0] * len(pairs)
    running_max = 0.0
    for rank, index in enumerate(sorted(range(len(pairs)), key=lambda i: pairs[i][1])):
        running_max = max(running_max, min(1.0, (len(pairs) - rank) * pairs[index][1]))
        adjusted[index] = running_max
    return HolmAdjustment(
        tuple(
            HolmComparison(name, p_value, adjusted[i], adjusted[i] <= alpha)
            for i, (name, p_value) in enumerate(pairs)
        ),
        float(alpha),
    )
