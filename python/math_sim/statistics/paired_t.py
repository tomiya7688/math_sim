"""Paired Student t statistic using complete observation pairs."""

from fractions import Fraction
import math
import statistics

from .descriptive import _collect
from .t_test import OneSampleT


# {
#   責務: [paired_t: 対応する観測差のt統計量を計算する],
#   処理: [1: 対応と欠損を確認する, 2: 差の平均と標準偏差から計算する],
#   引数: [before: 第1系列, after: 第2系列],
#   戻り値: [第2系列から第1系列を引いた差の検定統計量]
# }
def paired_t(before, after) -> OneSampleT:
    """Compute a paired t statistic for after minus before, excluding incomplete pairs."""
    left = list(before)
    right = list(after)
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
    sd = statistics.stdev(differences)
    if sd == 0:
        raise ValueError("Sample variance must be positive")
    mean = statistics.mean(differences)
    effect = float(mean / Fraction(sd))
    statistic = effect * math.sqrt(n)
    if not math.isfinite(statistic):
        raise OverflowError("Test statistic is not finite")
    return OneSampleT(float(mean), 0.0, statistic, n - 1, effect, n, missing)
