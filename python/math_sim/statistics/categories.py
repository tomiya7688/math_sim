"""Categorical frequency summaries."""

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass


# {
#   責務: [CategoryCount: カテゴリの件数と割合を保持する],
#   フィールド: [value: カテゴリ, count: 件数, proportion: 有効件数に対する割合]
# }
@dataclass(frozen=True)
class CategoryCount:
    value: str
    count: int
    proportion: float


# {
#   責務: [CategorySummary: カテゴリ列の集計結果を保持する],
#   フィールド: [count: 全件数, missing_count: 欠損件数, categories: カテゴリ別集計]
# }
@dataclass(frozen=True)
class CategorySummary:
    count: int
    missing_count: int
    categories: tuple[CategoryCount, ...]


# {
#   責務: [describe_categories: 文字列カテゴリの度数と割合を計算する],
#   処理: [1: 欠損を数える, 2: 有効件数を分母として集計する],
#   引数: [values: カテゴリ列],
#   戻り値: [カテゴリ要約]
# }
def describe_categories(values: Iterable[str | None]) -> CategorySummary:
    counts: Counter[str] = Counter()
    missing = 0
    for value in values:
        if value is None:
            missing += 1
        elif isinstance(value, str):
            counts[value] += 1
        else:
            raise TypeError("Expected string categories")
    valid = sum(counts.values())
    categories = tuple(
        CategoryCount(value, counts[value], counts[value] / valid)
        for value in sorted(counts)
    )
    return CategorySummary(valid + missing, missing, categories)
