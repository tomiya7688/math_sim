"""Seeded percentile bootstrap for the arithmetic mean."""

import random
import statistics
from dataclasses import dataclass

from .descriptive import _collect, quantile


# {
#   責務: [BootstrapMean: 平均の再標本化結果を保持する],
#   フィールド: [mean: 標本平均, lower: 下限, upper: 上限, valid_count: 有効件数, missing_count: 欠損件数, seed: 乱数種, resamples: 再標本化回数, confidence: 信頼水準]
# }
@dataclass(frozen=True)
class BootstrapMean:
    """Percentile interval and its reproducibility parameters."""

    mean: float | None
    lower: float | None
    upper: float | None
    valid_count: int
    missing_count: int
    seed: int
    resamples: int
    confidence: float


# {
#   責務: [bootstrap_mean: 固定乱数種で平均の区間を推定する],
#   処理: [1: 入力と設定を検証する, 2: 復元抽出して平均を計算する, 3: 分位点から区間を返す],
#   引数: [values: 数値列, seed: 乱数種, resamples: 抽出回数, confidence: 信頼水準],
#   戻り値: [平均と区間]
# }
def bootstrap_mean(
    values, *, seed: int, resamples: int = 1000, confidence: float = 0.95
) -> BootstrapMean:
    """Compute a percentile interval using independent draws with replacement."""
    if type(seed) is not int or type(resamples) is not int:
        raise TypeError("Seed and resamples must be integers")
    if resamples < 2:
        raise ValueError("At least two resamples are required")
    if isinstance(confidence, bool) or not isinstance(confidence, (float, int)):
        raise TypeError("Confidence must be numeric")
    if not 0 < confidence < 1:
        raise ValueError("Confidence must be between zero and one")
    data, missing = _collect(values)
    n = len(data)
    if not n:
        return BootstrapMean(None, None, None, 0, missing, seed, resamples, confidence)
    rng = random.Random(seed)
    means = sorted(statistics.mean(rng.choices(data, k=n)) for _ in range(resamples))
    tail = (1 - confidence) / 2
    return BootstrapMean(
        float(statistics.mean(data)),
        quantile(means, tail),
        quantile(means, 1 - tail),
        n,
        missing,
        seed,
        resamples,
        confidence,
    )
