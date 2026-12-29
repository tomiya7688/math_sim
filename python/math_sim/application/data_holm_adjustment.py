"""Apply Holm adjustment to a named family of comparisons."""

from dataclasses import dataclass

from math_sim.statistics.holm import HolmAdjustment, holm_adjustment


# {
#   責務: [HolmAdjustmentResult: 比較族と補正結果を保持する],
#   フィールド: [family_name: 比較族名, version: 契約版, adjustment: 補正結果]
# }
@dataclass(frozen=True)
class HolmAdjustmentResult:
    family_name: str
    version: str
    adjustment: HolmAdjustment


# {
#   責務: [DataHolmAdjustmentCommand: 名前付き比較族の補正を実行する],
#   フィールド: []
# }
class DataHolmAdjustmentCommand:
    """Adjust the supplied comparisons without retaining source data."""

    # {
    #   責務: [execute: 比較族名を確認して補正結果を返す],
    #   処理: [1: 比較族名を確認する, 2: Holm 補正を実行する],
    #   引数: [family_name: 比較族名, comparisons: 名前と p 値の組, alpha: 有意水準],
    #   戻り値: [比較族と補正結果]
    # }
    def execute(self, family_name, comparisons, *, alpha=0.05) -> HolmAdjustmentResult:
        if not isinstance(family_name, str) or not family_name.strip():
            raise ValueError("Family name must be nonempty")
        return HolmAdjustmentResult(
            family_name, "1", holm_adjustment(comparisons, alpha=alpha)
        )
