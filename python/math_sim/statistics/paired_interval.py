"""Confidence intervals for paired differences using Student t inversion."""

from fractions import Fraction
import math
import statistics

from .descriptive import _collect
from .mean_interval import MeanInterval, _critical_t, _interval_margin


# {
#   責務: [paired_confidence_interval: 対応する観測差の母平均の両側区間を求める],
#   処理: [1: 対応と欠損を確認する, 2: 差の平均区間を求める],
#   引数: [before: 第1系列, after: 第2系列, confidence: 信頼係数],
#   戻り値: [第2系列から第1系列を引いた差の区間]
# }
def paired_confidence_interval(
    before, after, *, confidence: float = 0.95
) -> MeanInterval:
    """Compute a two-sided interval for complete after-minus-before pairs."""
    left, right = list(before), list(after)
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
            differences.append(Fraction(bv[0]) - Fraction(av[0]))
    n = len(differences)
    if n < 2:
        raise ValueError("At least two complete pairs are required")
    variance = statistics.variance(differences)
    if variance == 0:
        raise ValueError("Sample variance must be positive")
    critical = _critical_t(confidence, n - 1)
    mean = statistics.mean(differences)
    margin = _interval_margin(variance / n, critical)
    lower, upper = float(mean - margin), float(mean + margin)
    if not all(math.isfinite(x) for x in (lower, upper)):
        raise OverflowError("Interval is outside the supported range")
    return MeanInterval(float(mean), lower, upper, confidence, n - 1, n, missing)
