"""Grouped numeric descriptive statistics."""

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import zip_longest

from .descriptive import NumericSummary, _collect, describe_numeric


# {
#   責務: [GroupedNumericSummary: 群名と数値要約を保持する],
#   フィールド: [group: 群名, summary: 数値要約]
# }
@dataclass(frozen=True)
class GroupedNumericSummary:
    group: str
    summary: NumericSummary


# {
#   責務: [describe_grouped_numeric: 群ごとの数値要約を返す],
#   処理: [1: 入力の対応と型を確認する, 2: 群名順に数値を集計する],
#   引数: [values: 数値列, groups: 群名列, sample: 標本分散を使うか],
#   戻り値: [群名順の数値要約]
# }
def describe_grouped_numeric(
    values: Iterable[float | None],
    groups: Iterable[str | None],
    *,
    sample: bool = False,
) -> tuple[GroupedNumericSummary, ...]:
    """Summarize aligned observations, excluding rows with missing group names."""
    if not isinstance(sample, bool):
        raise TypeError("sample must be bool")
    sentinel = object()
    by_group: dict[str, list[float | None]] = {}
    for value, group in zip_longest(values, groups, fillvalue=sentinel):
        if value is sentinel or group is sentinel:
            raise ValueError("Values and groups must have equal lengths")
        if group is None:
            _collect([value])
            continue
        if not isinstance(group, str):
            raise TypeError("Expected string groups")
        by_group.setdefault(group, []).append(value)
    return tuple(
        GroupedNumericSummary(group, describe_numeric(by_group[group], sample=sample))
        for group in sorted(by_group)
    )
