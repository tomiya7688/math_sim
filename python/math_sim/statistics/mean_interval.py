"""Confidence intervals for a population mean using Student t inversion."""

from dataclasses import dataclass
from fractions import Fraction
import math
import statistics

from .descriptive import _collect
from .student_t_probability import student_t_p_value


# {
#   責務: [_validate_confidence: 信頼係数の対応範囲を検証する],
#   処理: [1: 型と範囲を確認する],
#   引数: [confidence: 信頼係数],
#   戻り値: [なし]
# }
def _validate_confidence(confidence):
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        raise TypeError("Confidence must be numeric")
    if not 0 < confidence < 1:
        raise ValueError("Confidence must be between zero and one")
    if confidence < 1e-8:
        raise ValueError("Confidence is below the supported numerical range")


# {
#   責務: [_critical_t: 両側信頼区間の臨界値を求める],
#   処理: [1: 信頼係数を検証する, 2: 裾確率を二分探索する],
#   引数: [confidence: 信頼係数, df: 正の自由度],
#   戻り値: [正の臨界値]
# }
def _critical_t(confidence, df):
    _validate_confidence(confidence)
    target = 1 - confidence
    low, high = 0.0, 1.0
    while student_t_p_value(high, df) > target:
        high *= 2
        if not math.isfinite(high):
            raise OverflowError("Critical value is outside the supported range")
    for _ in range(100):
        middle = (low + high) / 2
        if student_t_p_value(middle, df) > target:
            low = middle
        else:
            high = middle
    return high


# {
#   責務: [_interval_margin: 中間値の範囲を保って区間の幅を求める],
#   処理: [1: 分散と臨界値を合成する, 2: 指数を分離して平方根を求める],
#   引数: [variance: 平均差の分散, critical: t 臨界値],
#   戻り値: [有理数で保持した区間の幅]
# }
def _interval_margin(variance: Fraction, critical: float) -> Fraction:
    squared = variance * Fraction(critical) ** 2
    if not squared:
        return Fraction(0)
    exponent = (squared.numerator.bit_length() - squared.denominator.bit_length()) // 2
    scaled = squared / (Fraction(2) ** (2 * exponent))
    return Fraction(math.sqrt(float(scaled))) * Fraction(2) ** exponent


# {
#   責務: [MeanInterval: 母平均の信頼区間と条件を保持する],
#   フィールド: [mean: 標本平均, lower: 下限, upper: 上限, confidence: 信頼係数, degrees_of_freedom: 自由度, valid_count: 有効件数, missing_count: 欠損件数]
# }
@dataclass(frozen=True)
class MeanInterval:
    """Two-sided interval for a mean under the Student t assumptions."""

    mean: float
    lower: float
    upper: float
    confidence: float
    degrees_of_freedom: int
    valid_count: int
    missing_count: int


# {
#   責務: [mean_confidence_interval: Student t 分布で母平均の両側区間を求める],
#   処理: [1: 入力を検証する, 2: 裾確率を二分探索する, 3: 区間を返す],
#   引数: [values: 数値列, confidence: 0と1の間の信頼係数],
#   戻り値: [区間と標本条件]
# }
def mean_confidence_interval(values, *, confidence: float = 0.95) -> MeanInterval:
    """Compute a two-sided interval for independent observations."""
    _validate_confidence(confidence)
    data, missing = _collect(values)
    n = len(data)
    if n < 2:
        raise ValueError("At least two observations are required")
    sd = statistics.stdev(data)
    if sd == 0:
        raise ValueError("Sample variance must be positive")
    mean = statistics.mean(data)
    margin = _critical_t(confidence, n - 1) * (sd / math.sqrt(n))
    lower, upper = mean - margin, mean + margin
    if not all(math.isfinite(x) for x in (lower, upper)):
        raise OverflowError("Interval is outside the supported range")
    return MeanInterval(mean, lower, upper, confidence, n - 1, n, missing)
