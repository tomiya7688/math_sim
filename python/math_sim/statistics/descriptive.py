"""Batch descriptive statistics for finite numeric observations."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from fractions import Fraction
import math
import statistics


# {
#   責務: [NumericSummary: 数値列の記述統計を保持する],
#   フィールド: [count: 全件数, valid_count: 有効件数, missing_count: 欠損件数, unique_count: 異なる値の数, mean: 平均, median: 中央値, modes: 最頻値, minimum: 最小値, maximum: 最大値, total: 合計, variance: 分散, stddev: 標準偏差, q1: 第一四分位点, q3: 第三四分位点, iqr: 四分位範囲, mad: 中央絶対偏差]
# }
@dataclass(frozen=True)
class NumericSummary:
    """Immutable numeric summary. Undefined statistics are None."""

    count: int
    valid_count: int
    missing_count: int
    unique_count: int
    mean: float | None
    median: float | None
    modes: tuple[float, ...]
    minimum: float | None
    maximum: float | None
    total: float
    variance: float | None
    stddev: float | None
    q1: float | None
    q3: float | None
    iqr: float | None
    mad: float | None


# {
#   責務: [_collect: 有効な数値と欠損件数を収集する],
#   処理: [1: 型と有限性を確認する, 2: 欠損を数えて数値を保持する],
#   引数: [values: 入力列],
#   戻り値: [有効な数値列と欠損件数]
# }
def _collect(values: Iterable[float | None]) -> tuple[list[float], int]:
    data: list[float] = []
    missing = 0
    for value in values:
        if value is None:
            missing += 1
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("Expected numeric observations")
        if isinstance(value, float):
            if math.isnan(value):
                missing += 1
                continue
            if not math.isfinite(value):
                raise ValueError("Infinite observations are unsupported")
        data.append(value)
    return data, missing


# {
#   責務: [_interpolate: 整列済み数値の分位点を計算する],
#   処理: [1: 隣接位置を求める, 2: 有理数で線形補間する],
#   引数: [data: 整列済み数値, p: 分位確率],
#   戻り値: [分位点]
# }
def _interpolate(data: list[float], p: Fraction) -> Fraction:
    position = (len(data) - 1) * p
    index = int(position)
    lower = Fraction(data[index])
    if index == len(data) - 1:
        return lower
    return lower + (Fraction(data[index + 1]) - lower) * (position - index)


# {
#   責務: [quantile: 線形補間による分位点を返す],
#   処理: [1: 確率と入力を検証する, 2: 整列して補間する],
#   引数: [values: 入力列, p: 0から1の確率],
#   戻り値: [分位点または欠損]
# }
def quantile(values: Iterable[float | None], p: float) -> float | None:
    """Return a type-7 quantile, excluding None and NaN."""
    if isinstance(p, bool) or not isinstance(p, (int, float)):
        raise TypeError("Probability must be numeric")
    if not 0 <= p <= 1:
        raise ValueError("Probability must be between 0 and 1")
    data, _ = _collect(values)
    if not data:
        return None
    return float(_interpolate(sorted(data), Fraction(p)))


# {
#   責務: [describe_numeric: 数値列の記述統計を計算する],
#   処理: [1: 欠損を分離する, 2: 集計と分位点を計算する, 3: 不変の結果を返す],
#   引数: [values: 入力列, sample: 標本分散を使うか],
#   戻り値: [数値要約]
# }
def describe_numeric(
    values: Iterable[float | None], *, sample: bool = False
) -> NumericSummary:
    """Summarize finite values. Overflow raises OverflowError."""
    data, missing = _collect(values)
    n = len(data)
    if not n:
        return NumericSummary(
            missing,
            0,
            missing,
            0,
            None,
            None,
            (),
            None,
            None,
            0.0,
            None,
            None,
            None,
            None,
            None,
            None,
        )
    data.sort()
    frequencies = Counter(data)
    highest = max(frequencies.values())
    modes = tuple(
        value for value in sorted(frequencies) if frequencies[value] == highest
    )
    median = _interpolate(data, Fraction(1, 2))
    q1 = _interpolate(data, Fraction(1, 4))
    q3 = _interpolate(data, Fraction(3, 4))
    deviations = sorted(abs(Fraction(value) - median) for value in data)
    middle = n // 2
    mad = (
        deviations[middle]
        if n % 2
        else (deviations[middle - 1] + deviations[middle]) / 2
    )
    total = float(sum((Fraction(value) for value in data), Fraction()))
    mean = float(statistics.mean(data))
    if sample and n < 2:
        variance = stddev = None
    elif sample:
        variance = float(statistics.variance(data))
        stddev = statistics.stdev(data)
    else:
        variance = float(statistics.pvariance(data))
        stddev = statistics.pstdev(data)
    return NumericSummary(
        n + missing,
        n,
        missing,
        len(frequencies),
        mean,
        float(median),
        modes,
        data[0],
        data[-1],
        total,
        variance,
        stddev,
        float(q1),
        float(q3),
        float(q3 - q1),
        float(mad),
    )
