"""Wilson score confidence intervals for a Bernoulli probability."""

from dataclasses import dataclass
from math import pi, sqrt
from statistics import NormalDist


# {
#   責務: [ProportionInterval: 比率の信頼区間と条件を保持する],
#   フィールド: [successes: 成功数, trials: 試行数, estimate: 標本比率, confidence: 信頼水準, lower: 下限, upper: 上限],
# }
@dataclass(frozen=True)
class ProportionInterval:
    """Approximate two-sided Wilson score interval."""

    successes: int
    trials: int
    estimate: float
    confidence: float
    lower: float
    upper: float


# {
#   責務: [proportion_interval: 独立ベルヌーイ試行のWilson信頼区間を求める],
#   処理: [1: 入力を検証する, 2: 正規分位点から区間を計算する],
#   引数: [successes: 成功数, trials: 試行数, confidence: 両側信頼水準],
#   戻り値: [ProportionInterval: 推定比率と区間],
# }
def proportion_interval(
    successes: int, trials: int, confidence: float = 0.95
) -> ProportionInterval:
    """Estimate a common probability using the approximate Wilson method.

    Trials must be independent and share a probability. Counts above 2**53
    are rejected to keep the floating-point calculation within integer precision.
    """
    if type(successes) is not int or type(trials) is not int:
        raise TypeError("Successes and trials must be integers")
    if not 1 <= trials <= 2**53 or not 0 <= successes <= trials:
        raise ValueError("Require 1 <= trials <= 2**53 and 0 <= successes <= trials")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        raise TypeError("Confidence must be numeric")
    if not 0 < confidence < 1:
        raise ValueError("Confidence must be between zero and one")
    if confidence < 0.0001:
        # Inverse erf series avoids rounding the tail probability to 0.5.
        squared = confidence * confidence
        z = (
            sqrt(pi / 2)
            * confidence
            * (1 + pi * squared / 12 + 7 * pi * pi * squared * squared / 480)
        )
    else:
        z = -NormalDist().inv_cdf((1 - confidence) / 2)
    p = successes / trials
    adjustment = z * z / trials
    center = (p + adjustment / 2) / (1 + adjustment)
    half = z * sqrt((p * (1 - p) + adjustment / 4) / trials) / (1 + adjustment)
    upper = min(1.0, center + half)
    # The product of the two roots avoids subtracting nearly equal numbers.
    lower = p * p / ((1 + adjustment) * upper) if upper else 0.0
    if successes == 0:
        lower = 0.0
    if successes == trials:
        upper = 1.0
    return ProportionInterval(
        successes, trials, p, float(confidence), min(p, lower), max(p, upper)
    )
