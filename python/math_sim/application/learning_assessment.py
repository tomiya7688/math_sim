"""Application entry point for assessing a learner's calculation trace."""

from math_sim.learning.assessment import TraceAssessment, assess_trace
from math_sim.learning.expression import Expr, ExpressionContext
from math_sim.learning.trace import CalculationTrace


# {
#   責務: [AssessLearningTraceCommand: 課題の条件に対して途中式を照合する]
#   フィールド: [なし: 呼出間の状態を保持しない]
# }
class AssessLearningTraceCommand:
    """Assess a submission against anchors supplied by the exercise owner."""

    # {
    #   責務: [execute: 課題の期待式と解釈条件で提出を照合する],
    #   処理: [1: 規則を再実行して課題と照合する, 2: 状態と条件を呼出側へ返す],
    #   引数: [trace: 提出された途中式, expected_input: 課題の初期式, expected_output: 課題の目標式, expected_context: 課題の解釈条件],
    #   戻り値: [照合結果],
    #   エラー: [入力の型が不正ならTypeError]
    # }
    def execute(
        self,
        trace: CalculationTrace,
        *,
        expected_input: Expr,
        expected_output: Expr,
        expected_context: ExpressionContext | None,
    ) -> TraceAssessment:
        """Preserve assessment statuses and conditions for application callers."""
        return assess_trace(
            trace,
            expected_input=expected_input,
            expected_output=expected_output,
            expected_context=expected_context,
        )
