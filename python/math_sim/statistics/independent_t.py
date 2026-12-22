"""Independent two-sample Welch t statistic."""

from dataclasses import dataclass
from fractions import Fraction
import math
import statistics

from .descriptive import _collect


# {
#   責務: [IndependentT: 独立2標本の検定結果と条件を保持する],
#   フィールド: [mean_a: 第1標本平均, mean_b: 第2標本平均, statistic: Welch統計量, degrees_of_freedom: 自由度, effect_size: Cohenのd, valid_count_a: 第1有効件数, valid_count_b: 第2有効件数, missing_count_a: 第1欠損件数, missing_count_b: 第2欠損件数]
# }
@dataclass(frozen=True)
class IndependentT:
    """Welch statistic and pooled-standard-deviation Cohen's d."""

    mean_a: float
    mean_b: float
    statistic: float
    degrees_of_freedom: float
    effect_size: float
    valid_count_a: int
    valid_count_b: int
    missing_count_a: int
    missing_count_b: int


# {
#   責務: [_sqrt_fraction: 有理数の平方根を中間値の桁あふれを避けて求める],
#   処理: [1: 指数で値を調整する, 2: 平方根を復元する],
#   引数: [value: 非負の有理数],
#   戻り値: [平方根]
# }
def _sqrt_fraction(value: Fraction) -> float:
    """Take a square root without overflowing or underflowing the squared value."""
    if not value:
        return 0.0
    exponent = (value.numerator.bit_length() - value.denominator.bit_length()) // 2
    scaled = value / (Fraction(2) ** (2 * exponent))
    return math.ldexp(math.sqrt(float(scaled)), exponent)


# {
#   責務: [independent_t: 独立2標本のWelch統計量を計算する],
#   処理: [1: 標本を検証する, 2: 統計量と効果量を計算する],
#   引数: [a: 第1標本, b: 第2標本],
#   戻り値: [第1標本から第2標本を引いた統計量と効果量]
# }
def independent_t(a, b) -> IndependentT:
    """Compute Welch's t and pooled Cohen's d for independent samples."""
    left, missing_a = _collect(a)
    right, missing_b = _collect(b)
    na, nb = len(left), len(right)
    if na < 2 or nb < 2:
        raise ValueError("At least two observations per sample are required")
    va, vb = (
        statistics.variance(map(Fraction, left)),
        statistics.variance(map(Fraction, right)),
    )
    if va + vb == 0:
        raise ValueError("Combined sample variance must be positive")
    ma, mb = statistics.mean(map(Fraction, left)), statistics.mean(map(Fraction, right))
    difference = ma - mb
    se2 = va / na + vb / nb
    df = se2**2 / ((va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1))
    pooled = ((na - 1) * va + (nb - 1) * vb) / (na + nb - 2)
    # Taking square roots of ratios avoids overflow in intermediate variances.
    statistic = _sqrt_fraction(difference**2 / se2) * (-1 if difference < 0 else 1)
    effect = _sqrt_fraction(difference**2 / pooled) * (-1 if difference < 0 else 1)
    if not math.isfinite(statistic) or not math.isfinite(effect):
        raise OverflowError("Test statistic is not finite")
    return IndependentT(
        float(ma), float(mb), statistic, float(df), effect, na, nb, missing_a, missing_b
    )
