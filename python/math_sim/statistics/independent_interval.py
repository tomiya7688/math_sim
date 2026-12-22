"""Two-sided Welch confidence intervals for independent mean differences."""

from dataclasses import dataclass
from fractions import Fraction
import math
import statistics

from .descriptive import _collect
from .independent_t import _sqrt_fraction
from .mean_interval import _critical_t


# {
#   責務: [IndependentInterval: 独立標本の平均差の区間を保持する],
#   フィールド: [mean_a: 第1平均, mean_b: 第2平均, difference: 平均差, lower: 下限, upper: 上限, confidence: 信頼係数, degrees_of_freedom: 自由度, valid_count_a: 第1有効件数, valid_count_b: 第2有効件数, missing_count_a: 第1欠損件数, missing_count_b: 第2欠損件数]
# }
@dataclass(frozen=True)
class IndependentInterval:
    """Welch interval for the first population mean minus the second."""

    mean_a: float
    mean_b: float
    difference: float
    lower: float
    upper: float
    confidence: float
    degrees_of_freedom: float
    valid_count_a: int
    valid_count_b: int
    missing_count_a: int
    missing_count_b: int


# {
#   責務: [independent_confidence_interval: Welch 法で平均差の区間を求める],
#   処理: [1: 標本を検証する, 2: 自由度と臨界値を求める, 3: 区間を返す],
#   引数: [a: 第1標本, b: 第2標本, confidence: 信頼係数],
#   戻り値: [平均差と区間]
# }
def independent_confidence_interval(
    a, b, *, confidence: float = 0.95
) -> IndependentInterval:
    """Compute a two-sided Welch interval for independent samples."""
    left, missing_a = _collect(a)
    right, missing_b = _collect(b)
    na, nb = len(left), len(right)
    if na < 2 or nb < 2:
        raise ValueError("At least two observations per sample are required")
    va = statistics.variance(map(Fraction, left))
    vb = statistics.variance(map(Fraction, right))
    se2 = va / na + vb / nb
    if not se2:
        raise ValueError("Combined sample variance must be positive")
    ma = statistics.mean(map(Fraction, left))
    mb = statistics.mean(map(Fraction, right))
    difference = ma - mb
    df = float(se2**2 / ((va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1)))
    critical = _critical_t(confidence, df)
    margin = Fraction(critical) * Fraction(_sqrt_fraction(se2))
    lower, upper = float(difference - margin), float(difference + margin)
    result = (float(ma), float(mb), float(difference), lower, upper)
    if not all(math.isfinite(x) for x in result):
        raise OverflowError("Interval is outside the supported range")
    return IndependentInterval(*result, confidence, df, na, nb, missing_a, missing_b)
