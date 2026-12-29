"""Exact binomial test for independent Bernoulli observations."""

from dataclasses import dataclass
from fractions import Fraction


# {
#   責務: [BinomialTest: 二項検定の条件と結果を保持する],
#   処理: [1: 成功数と試行数、帰無確率、対立仮説、p値を保持する],
#   引数: [successes: 成功数, trials: 試行数, null_probability: 帰無確率, alternative: 対立仮説, p_value: p値],
#   戻り値: [BinomialTest: 不変の検定結果]
# }
@dataclass(frozen=True)
class BinomialTest:
    """Result of an exact test of a Bernoulli probability."""

    successes: int
    trials: int
    null_probability: float
    alternative: str
    p_value: float


# {
#   責務: [binomial_test: 二項分布の正確検定を行う],
#   処理: [1: 入力を検証する, 2: 帰無分布の確率を合計する],
#   引数: [successes: 成功数, trials: 試行数, null_probability: 帰無仮説の成功確率, alternative: 対立仮説],
#   戻り値: [BinomialTest: 検定結果]
# }
def binomial_test(
    successes: int, trials: int, null_probability: float, alternative: str = "two-sided"
) -> BinomialTest:
    """Test independent trials with a common success probability.

    Two-sided probabilities sum outcomes no more likely than the observed one.
    The trial limit bounds the cost of exact integer arithmetic.
    """
    if type(successes) is not int or type(trials) is not int:
        raise TypeError("Successes and trials must be integers")
    if not 1 <= trials <= 1000 or not 0 <= successes <= trials:
        raise ValueError("Require 1 <= trials <= 1000 and 0 <= successes <= trials")
    if isinstance(null_probability, bool) or not isinstance(
        null_probability, (int, float)
    ):
        raise TypeError("Null probability must be numeric")
    if not 0 <= null_probability <= 1:
        raise ValueError("Null probability must be between zero and one")
    if alternative not in ("two-sided", "less", "greater"):
        raise ValueError("Unknown alternative")
    p = Fraction(null_probability)
    a, b = p.numerator, p.denominator
    if a == 0 or a == b:
        certain = 0 if a == 0 else trials
        if alternative == "less":
            value = float(certain <= successes)
        elif alternative == "greater":
            value = float(certain >= successes)
        else:
            value = float(certain == successes)
    else:
        weights = [(b - a) ** trials]
        for k in range(trials):
            weights.append(weights[-1] * (trials - k) * a // ((k + 1) * (b - a)))
        if alternative == "less":
            total = sum(weights[: successes + 1])
        elif alternative == "greater":
            total = sum(weights[successes:])
        else:
            total = sum(weight for weight in weights if weight <= weights[successes])
        value = float(Fraction(total, b**trials))
    return BinomialTest(successes, trials, float(p), alternative, value)
