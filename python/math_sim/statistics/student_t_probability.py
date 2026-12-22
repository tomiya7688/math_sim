"""Student t tail probabilities using the regularized incomplete beta function."""

import math


# {
#   責務: [_beta_fraction: 不完全ベータ関数の連分数を評価する],
#   処理: [1: 連分数を反復する, 2: 収束値を返す],
#   引数: [a: 第1形状, b: 第2形状, x: 評価点],
#   戻り値: [連分数値]
# }
def _beta_fraction(a: float, b: float, x: float) -> float:
    tiny = 1e-300
    c = 1.0
    d = 1.0 - (a + b) * x / (a + 1.0)
    d = 1.0 / (d if abs(d) >= tiny else tiny)
    h = d
    for m in range(1, 10001):
        for numerator in (
            m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
            -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1)),
        ):
            d = 1.0 + numerator * d
            c = 1.0 + numerator / c
            d = 1.0 / (d if abs(d) >= tiny else tiny)
            c = c if abs(c) >= tiny else tiny
            delta = d * c
            h *= delta
        if abs(delta - 1.0) < 3e-14:
            return h
    raise ArithmeticError("Incomplete beta continued fraction did not converge")


# {
#   責務: [_log_beta_half: ベータ関数 B(a, 1/2) の対数を求める],
#   処理: [1: 大きな形状では漸近式を使う, 2: 対数値を返す],
#   引数: [a: 正の形状],
#   戻り値: [対数ベータ関数]
# }
def _log_beta_half(a: float) -> float:
    if a > 100000:
        return (
            0.5 * (math.log(math.pi) - math.log(a)) + 1 / (8 * a) - (1 / a) ** 3 / 192
        )
    return math.lgamma(a) + math.lgamma(0.5) - math.lgamma(a + 0.5)


# {
#   責務: [_log_one_plus_exp: 指数の桁あふれを避けて log(1+exp(x)) を求める],
#   処理: [1: 符号で式を選ぶ, 2: 対数値を返す],
#   引数: [x: 指数の入力],
#   戻り値: [対数値]
# }
def _log_one_plus_exp(x: float) -> float:
    return max(x, 0.0) + math.log1p(math.exp(-abs(x)))


# {
#   責務: [_large_df_tail: 大きな自由度で正規分布からの補正を求める],
#   処理: [1: 正規分布の裾を求める, 2: 自由度の逆数による補正を加える],
#   引数: [t: 非負の統計量, df: 大きな自由度],
#   戻り値: [両側確率]
# }
def _large_df_tail(t: float, df: float) -> float:
    """Avoid loss of precision in the beta fraction at large degrees of freedom."""
    if t >= 40:
        return 0.0
    inv = 1 / df
    correction = (t**3 + t) * inv / 4
    correction += (3 * t**7 - 7 * t**5 - 5 * t**3 - 3 * t) * inv**2 / 96
    return (
        math.erfc(t / math.sqrt(2))
        + math.sqrt(2 / math.pi) * math.exp(-t * t / 2) * correction
    )


# {
#   責務: [student_t_p_value: Student t 分布の片側または両側確率を求める],
#   処理: [1: 入力を検証する, 2: 不完全ベータ関数から裾確率を求める, 3: 対立仮説に応じて返す],
#   引数: [statistic: t 統計量, degrees_of_freedom: 正の自由度, alternative: two-sided、less、greater],
#   戻り値: [p 値]
# }
def student_t_p_value(
    statistic: float, degrees_of_freedom: float, *, alternative: str = "two-sided"
) -> float:
    """Return the p-value for a finite t statistic and positive finite degrees of freedom."""
    for value in (statistic, degrees_of_freedom):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("Statistic and degrees of freedom must be numbers")
    try:
        statistic, df = float(statistic), float(degrees_of_freedom)
    except OverflowError as exc:
        raise ValueError("Inputs must be finite") from exc
    if not math.isfinite(statistic) or not math.isfinite(df) or df <= 0:
        raise ValueError(
            "Statistic must be finite and degrees of freedom positive and finite"
        )
    if alternative not in ("two-sided", "less", "greater"):
        raise ValueError("Unknown alternative")
    if statistic == 0:
        two_sided = 1.0
    elif df / 2 == 0:
        # For the smallest subnormal df, every finite t has two-sided p rounding to 1.
        two_sided = 1.0
    elif df >= 100000000:
        two_sided = _large_df_tail(abs(statistic), df)
    else:
        log_ratio = 2 * math.log(abs(statistic)) - math.log(df)
        log_x = -_log_one_plus_exp(log_ratio)
        log_y = -_log_one_plus_exp(-log_ratio)
        a = df / 2
        factor = a * log_x + 0.5 * log_y - _log_beta_half(a)
        x, y = math.exp(log_x), math.exp(log_y)
        if x < (a + 1) / (a + 2.5):
            two_sided = math.exp(factor) * _beta_fraction(a, 0.5, x) / a
        else:
            two_sided = 1 - math.exp(factor) * _beta_fraction(0.5, a, y) / 0.5
        two_sided = min(1.0, max(0.0, two_sided))
    if alternative == "two-sided":
        return two_sided
    tail = two_sided / 2
    return tail if (statistic < 0) == (alternative == "less") else 1 - tail
