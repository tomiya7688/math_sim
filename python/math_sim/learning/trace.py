"""Immutable records of calculation steps and their verification status."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .expression import Expr, ExpressionContext, same_expression


# {
#   責務: [
#     VerificationStatus: 外部検証の状態を表す
#   ],
#   フィールド: [
#     UNVERIFIED: 未検証
#     CONDITIONAL: 条件付き検証
#     VERIFIED: 外部検証済み
#   ]
# }
class VerificationStatus(str, Enum):
    """Report the result of an external check without asserting a general proof."""

    UNVERIFIED = "unverified"
    CONDITIONAL = "conditional"
    VERIFIED = "verified"


# {
#   責務: [
#     CalculationStep: 式の変形と適用条件を記録する
#   ],
#   フィールド: [
#     rule_id: 適用規則の識別子
#     input_expr: 変形前の式
#     output_expr: 変形後の式
#     conditions: 適用の前提条件
#     explanation: 変形の説明
#     verification: 外部検証の状態
#     expression_path: 入力式内の適用箇所
#   ]
# }
@dataclass(frozen=True)
class CalculationStep:
    """Describe one transformation and the conditions under which it applies."""

    rule_id: str
    input_expr: Expr
    output_expr: Expr
    conditions: tuple[str, ...]
    explanation: str
    verification: VerificationStatus = VerificationStatus.UNVERIFIED
    expression_path: tuple[int, ...] = ()

    # {
    #   責務: [
    #     __post_init__: ステップの契約を検査する
    #   ],
    #   処理: [
    #     1: 式と説明を検査する,
    #     2: 条件と適用箇所を検査する
    #   ],
    #   引数: [],
    #   戻り値: [],
    #   エラー: [不正な型または値]
    # }
    def __post_init__(self) -> None:
        if not isinstance(self.rule_id, str) or not self.rule_id.strip():
            raise ValueError("rule_id must be a nonempty string")
        if not isinstance(self.input_expr, Expr) or not isinstance(
            self.output_expr, Expr
        ):
            raise TypeError("input and output must be expressions")
        if not isinstance(self.conditions, tuple) or not all(
            isinstance(condition, str) and condition.strip()
            for condition in self.conditions
        ):
            raise ValueError("conditions must be a tuple of nonempty strings")
        if not isinstance(self.explanation, str) or not self.explanation.strip():
            raise ValueError("explanation must be a nonempty string")
        if not isinstance(self.verification, VerificationStatus):
            raise TypeError("verification must be a VerificationStatus")
        if not isinstance(self.expression_path, tuple) or not all(
            type(index) is int and index >= 0 for index in self.expression_path
        ):
            raise ValueError("expression_path must contain nonnegative integer indices")
        node = self.input_expr
        for index in self.expression_path:
            if index >= len(node.args):
                raise ValueError(
                    "expression_path does not identify an input expression"
                )
            node = node.args[index]
        if self.verification is VerificationStatus.CONDITIONAL and not self.conditions:
            raise ValueError("conditional verification requires conditions")


# {
#   責務: [
#     CalculationTrace: 連続する変形を順序付きで記録する
#   ],
#   フィールド: [
#     steps: 変形の列
#     context: 式の解釈条件
#   ]
# }
@dataclass(frozen=True)
class CalculationTrace:
    """An ordered, structurally continuous series of calculation steps."""

    steps: tuple[CalculationStep, ...]
    context: ExpressionContext | None = None

    # {
    #   責務: [
    #     __post_init__: トレースの連続性を検査する
    #   ],
    #   処理: [
    #     1: ステップと文脈の型を検査する,
    #     2: 隣接する式の一致を確認する
    #   ],
    #   引数: [],
    #   戻り値: [],
    #   エラー: [空または不連続なトレース]
    # }
    def __post_init__(self) -> None:
        if not isinstance(self.steps, tuple) or not all(
            isinstance(step, CalculationStep) for step in self.steps
        ):
            raise TypeError("steps must be a tuple of calculation steps")
        if not self.steps:
            raise ValueError("a trace must contain at least one step")
        if self.context is not None and not isinstance(self.context, ExpressionContext):
            raise TypeError("context must be an ExpressionContext or None")
        for previous, following in zip(self.steps, self.steps[1:]):
            if not same_expression(previous.output_expr, following.input_expr):
                raise ValueError("adjacent steps must share the same expression")
