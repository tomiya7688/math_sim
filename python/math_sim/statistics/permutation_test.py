"""Seeded Monte Carlo permutation test for independent sample means."""

import math
import random
from fractions import Fraction
from itertools import islice


# {
#   責務: [independent_permutation_test: 独立二標本の平均差を並べ替えで検定する],
#   処理: [1: 入力と計算量を検証する, 2: ラベルを並べ替え裾確率を推定する],
#   引数: [first: 第1標本, second: 第2標本, alternative: 対立仮説, resamples: 並べ替え回数, seed: 乱数種],
#   戻り値: [検定統計量と推定p値および再現条件],
#   エラー: [不正な入力または計算量超過],
# }
def independent_permutation_test(
    first, second, *, alternative="two-sided", resamples=999, seed=0
):
    """Estimate a mean-difference test under exchangeable independent labels."""
    if alternative not in ("two-sided", "greater", "less"):
        raise ValueError("Unknown alternative")
    if type(resamples) is not int or not 1 <= resamples <= 9999:
        raise ValueError("Resamples must be an integer between 1 and 9999")
    if type(seed) is not int:
        raise TypeError("Seed must be an integer")
    samples = []
    for source in (first, second):
        values = list(islice(iter(source), 2001))
        if not values or len(values) > 2000:
            raise ValueError("Each sample must contain 1 to 2000 values")
        for value in values:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError("Samples must be numeric")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError("Samples must be finite")
        samples.append(values)
    left, right = samples
    if (
        len(left) + len(right) > 2000
        or (len(left) + len(right)) * resamples > 2_000_000
    ):
        raise ValueError("Permutation workload exceeds the supported limit")
    n, m = len(left), len(right)
    ratios = [value.as_integer_ratio() for value in left + right]
    scale = max(denominator for _, denominator in ratios)
    pooled = [numerator * (scale // denominator) for numerator, denominator in ratios]
    total = sum(pooled)

    # {
    #   責務: [difference: 平均差の分子を整数で計算する],
    #   処理: [1: 第1群の和から共通分母の分子を求める],
    #   引数: [values: 並べ替えた標本],
    #   戻り値: [平均差の分子],
    # }
    def difference(values):
        first_sum = sum(values[:n])
        return first_sum * m - (total - first_sum) * n

    observed = difference(pooled)
    try:
        statistic = float(Fraction(observed, scale * n * m))
    except OverflowError as exc:
        raise ValueError("Mean difference must be finite") from exc
    rng = random.Random(seed)
    extreme = 0
    for _ in range(resamples):
        rng.shuffle(pooled)
        value = difference(pooled)
        if alternative == "two-sided":
            extreme += abs(value) >= abs(observed)
        elif alternative == "less":
            extreme += value <= observed
        else:
            extreme += value >= observed
    return {
        "statistic": statistic,
        "p_value": (extreme + 1) / (resamples + 1),
        "resamples": resamples,
        "seed": seed,
        "alternative": alternative,
    }
