"""Assess a learner's rule trace against an exercise's explicit anchors."""

from dataclasses import dataclass
from enum import Enum

from .expression import Expr, ExpressionContext, same_expression
from .plan import validate_trace_replay
from .trace import CalculationTrace, VerificationStatus


# {
#   責務: [AssessmentStatus: 途中式の照合結果を区別する],
#   フィールド: [MATCHED: 検証済みの規則で到達, CONDITIONAL: 条件付きで到達, UNVERIFIED: 未検証で到達, INVALID: 再実行不一致, INCOMPLETE: 期待式に未到達]
# }
class AssessmentStatus(str, Enum):
    """Describe the evidence available for an attempted derivation."""

    MATCHED = "matched"
    CONDITIONAL = "conditional"
    UNVERIFIED = "unverified"
    INVALID = "invalid"
    INCOMPLETE = "incomplete"


# {
#   責務: [TraceAssessment: 学習者の途中式の照合結果を保持する],
#   フィールド: [status: 照合状態, conditions: 未解決の前提条件, message: 結果の説明]
# }
@dataclass(frozen=True)
class TraceAssessment:
    """Report a bounded trace assessment and its outstanding conditions."""

    status: AssessmentStatus
    conditions: tuple[str, ...]
    message: str


# {
#   責務: [assess_trace: 課題の式と解釈条件に対して途中式を照合する],
#   処理: [1: 引数と規則の再実行を確認する, 2: 到達式と検証状態を評価する],
#   引数: [trace: 学習者の途中式, expected_input: 課題の初期式, expected_output: 目標式, expected_context: 課題の解釈条件],
#   戻り値: [照合結果], エラー: [引数の型が不正]
# }
def assess_trace(
    trace: CalculationTrace,
    *,
    expected_input: Expr,
    expected_output: Expr,
    expected_context: ExpressionContext | None,
) -> TraceAssessment:
    """Assess rule replay without treating structural equality as a proof."""
    if not isinstance(trace, CalculationTrace):
        raise TypeError("trace must be a CalculationTrace")
    if not isinstance(expected_input, Expr) or not isinstance(expected_output, Expr):
        raise TypeError("expected_input and expected_output must be expressions")
    if expected_context is not None and not isinstance(
        expected_context, ExpressionContext
    ):
        raise TypeError("expected_context must be an ExpressionContext or None")
    try:
        validate_trace_replay(
            trace, expected_input=expected_input, expected_context=expected_context
        )
    except ValueError as exc:
        return TraceAssessment(AssessmentStatus.INVALID, (), str(exc))
    conditions = tuple(
        dict.fromkeys(c for step in trace.steps for c in step.conditions)
    )
    if not same_expression(trace.steps[-1].output_expr, expected_output):
        return TraceAssessment(
            AssessmentStatus.INCOMPLETE, conditions, "Target expression not reached."
        )
    statuses = {step.verification for step in trace.steps}
    if conditions or VerificationStatus.CONDITIONAL in statuses:
        message = "Conditions require confirmation."
        if VerificationStatus.UNVERIFIED in statuses:
            message += " Some steps also remain unverified."
        return TraceAssessment(AssessmentStatus.CONDITIONAL, conditions, message)
    if VerificationStatus.UNVERIFIED in statuses:
        return TraceAssessment(
            AssessmentStatus.UNVERIFIED, (), "Rule verification remains unconfirmed."
        )
    return TraceAssessment(
        AssessmentStatus.MATCHED, (), "All replayed steps are verified."
    )
