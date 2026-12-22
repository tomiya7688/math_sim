"""One-sample Student t statistic for finite observations."""

from dataclasses import dataclass
import math
from fractions import Fraction
import statistics

from .descriptive import _collect


# {
#   責務: [OneSampleT: 1標本t統計量の計算条件と結果を保持する],
#   フィールド: [mean: 標本平均, null_mean: 帰無仮説の平均, statistic: t統計量, degrees_of_freedom: 自由度, effect_size: Cohenのd, valid_count: 有効件数, missing_count: 欠損件数]
# }
@dataclass(frozen=True)
class OneSampleT:
    """Two-sided test inputs and standardized mean difference."""

    mean: float
    null_mean: float
    statistic: float
    degrees_of_freedom: int
    effect_size: float
    valid_count: int
    missing_count: int


# {
#   責務: [one_sample_t: 1標本t統計量と標準化効果量を計算する],
#   処理: [1: 入力と標本分散を確認する, 2: 統計量と効果量を計算する],
#   引数: [values: 数値列, null_mean: 帰無仮説の平均],
#   戻り値: [統計量と計算条件]
# }
def one_sample_t(values, *, null_mean: float) -> OneSampleT:
    """Compute t and Cohen's d; reject undefined zero-variance samples."""
    if isinstance(null_mean, bool) or not isinstance(null_mean, (int, float)):
        raise TypeError("Null mean must be numeric")
    try:
        finite = math.isfinite(null_mean)
    except OverflowError as exc:
        raise ValueError("Null mean is outside the supported range") from exc
    if not finite:
        raise ValueError("Null mean must be finite")
    data, missing = _collect(values)
    n = len(data)
    if n < 2:
        raise ValueError("At least two observations are required")
    sd = statistics.stdev(data)
    if sd == 0:
        raise ValueError("Sample variance must be positive")
    mean = statistics.mean(data)
    difference = (
        sum((Fraction(value) - Fraction(null_mean) for value in data), Fraction()) / n
    )
    effect = float(difference / Fraction(sd))
    statistic = effect * math.sqrt(n)
    if not math.isfinite(statistic):
        raise OverflowError("Test statistic is not finite")
    return OneSampleT(mean, null_mean, statistic, n - 1, effect, n, missing)
