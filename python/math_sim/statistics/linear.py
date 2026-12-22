"""Simple ordinary least squares with an intercept."""

from collections.abc import Iterable
from dataclasses import dataclass
from fractions import Fraction
import math


# {
#   責務: [LinearFit: 単回帰の結果を保持する],
#   フィールド: [count: 有効組数, missing_count: 欠損組数, slope: 傾き, intercept: 切片, r_squared: 決定係数]
# }
@dataclass(frozen=True)
class LinearFit:
    """Undefined coefficients and R squared are represented by None."""

    count: int
    missing_count: int
    slope: float | None
    intercept: float | None
    r_squared: float | None


# {
#   責務: [linear_fit: 対応する数値組から単回帰を計算する],
#   処理: [1: 欠損と有限性を検証する, 2: 中心化平方和から係数を求める],
#   引数: [pairs: 説明変数と目的変数の組],
#   戻り値: [切片を含む最小二乗回帰結果]
# }
def linear_fit(pairs: Iterable[tuple[float | None, float | None]]) -> LinearFit:
    """Fit y on x, dropping pairs containing None or NaN.

    Constant x makes coefficients undefined. Constant y makes R squared undefined.
    Infinite values and nonnumeric observations are rejected.
    """
    data: list[tuple[Fraction, Fraction]] = []
    missing = 0
    for x, y in pairs:
        for value in (x, y):
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, (int, float))
            ):
                raise TypeError("Expected numeric observations")
            if isinstance(value, float) and math.isinf(value):
                raise ValueError("Infinite observations are unsupported")
        if (
            x is None
            or y is None
            or any(isinstance(v, float) and math.isnan(v) for v in (x, y))
        ):
            missing += 1
            continue
        data.append((Fraction(x), Fraction(y)))
    n = len(data)
    if n < 2:
        return LinearFit(n, missing, None, None, None)
    sx = sum(x for x, _ in data)
    sy = sum(y for _, y in data)
    xx = n * sum(x * x for x, _ in data) - sx * sx
    yy = n * sum(y * y for _, y in data) - sy * sy
    xy = n * sum(x * y for x, y in data) - sx * sy
    if not xx:
        return LinearFit(n, missing, None, None, None)
    slope = xy / xx
    intercept = (sy - slope * sx) / n
    try:
        slope_float, intercept_float = float(slope), float(intercept)
    except OverflowError as error:
        raise ValueError("Regression coefficients exceed float range") from error
    return LinearFit(
        n,
        missing,
        slope_float,
        intercept_float,
        float(xy * xy / (xx * yy)) if yy else None,
    )
