"""Application entry point for running a preset learning exercise."""

from dataclasses import dataclass
from fractions import Fraction

from math_sim.application.learning_assessment import AssessLearningTraceCommand
from math_sim.learning.assessment import TraceAssessment
from math_sim.learning.expression import Expr
from math_sim.learning.plan import RuleRequest, execute_plan
from math_sim.learning.trace import CalculationTrace

_PRESET_EXERCISES = {
    "addition": (
        Expr.add(Expr.constant(2), Expr.constant(3)),
        Expr.constant(5),
        (RuleRequest("arithmetic.add_constants"),),
    ),
    "power_zero": (
        Expr.power(Expr.symbol("x"), Expr.constant(0)),
        Expr.constant(1),
        (RuleRequest("arithmetic.remove_power_zero"),),
    ),
    "distribution": (
        Expr.multiply(Expr.constant(2), Expr.add(Expr.symbol("x"), Expr.constant(3))),
        Expr.add(Expr.multiply(Expr.constant(2), Expr.symbol("x")), Expr.constant(6)),
        (
            RuleRequest("arithmetic.distribute_multiplication"),
            RuleRequest("arithmetic.multiply_constants", (1,)),
        ),
    ),
    "like_terms": (
        Expr.add(
            Expr.multiply(
                Expr.constant(2), Expr.add(Expr.symbol("x"), Expr.constant(3))
            ),
            Expr.multiply(Expr.constant(4), Expr.symbol("x")),
        ),
        Expr.add(Expr.multiply(Expr.constant(6), Expr.symbol("x")), Expr.constant(6)),
        (
            RuleRequest("arithmetic.distribute_multiplication", (0,)),
            RuleRequest("arithmetic.combine_like_terms"),
            RuleRequest("arithmetic.multiply_constants", (1,)),
        ),
    ),
    "factor": (
        Expr.add(Expr.multiply(Expr.constant(4), Expr.symbol("x")), Expr.constant(6)),
        Expr.multiply(
            Expr.constant(2),
            Expr.add(
                Expr.multiply(Expr.constant(2), Expr.symbol("x")), Expr.constant(3)
            ),
        ),
        (RuleRequest("arithmetic.factor_common_constant"),),
    ),
    "reciprocal_cancel": (
        Expr.multiply(
            Expr.symbol("x"), Expr.power(Expr.symbol("x"), Expr.constant(-1))
        ),
        Expr.constant(1),
        (RuleRequest("arithmetic.cancel_reciprocal_product"),),
    ),
    "fraction_distribute": (
        Expr.multiply(
            Expr.constant(Fraction(1, 2)), Expr.add(Expr.symbol("x"), Expr.constant(4))
        ),
        Expr.add(
            Expr.multiply(Expr.constant(Fraction(1, 2)), Expr.symbol("x")),
            Expr.constant(2),
        ),
        (
            RuleRequest("arithmetic.distribute_multiplication"),
            RuleRequest("arithmetic.multiply_constants", (1,)),
        ),
    ),
}


# {
#   責務: [LearningTraceResult: 実行した途中式と課題照合の結果を保持する],
#   フィールド: [trace: 実行した途中式, assessment: 課題との照合結果]
# }
@dataclass(frozen=True)
class LearningTraceResult:
    """Hold a preset exercise trace together with its assessment."""

    trace: CalculationTrace
    assessment: TraceAssessment


# {
#   責務: [LearningTraceCommand: 固定課題に規則列を適用して照合する],
#   フィールド: [なし: 呼出間の状態を保持しない]
# }
class LearningTraceCommand:
    """Execute a preset exercise plan and assess it against the exercise target."""

    # {
    #   責務: [exercise_names: 選択できる課題名を定義順に返す],
    #   処理: [1: 固定課題の名前を取り出す],
    #   引数: [],
    #   戻り値: [課題名の列]
    # }
    def exercise_names(self) -> tuple[str, ...]:
        """List the preset exercises a caller may submit."""
        return tuple(_PRESET_EXERCISES)

    # {
    #   責務: [default_requests: 課題を目標まで解く既定の規則列を返す],
    #   処理: [1: 課題名を検査する, 2: 保存した規則列を返す],
    #   引数: [exercise: 課題名],
    #   戻り値: [規則要求の列],
    #   エラー: [未知や型違いの課題名はValueError]
    # }
    def default_requests(self, exercise: str) -> tuple[RuleRequest, ...]:
        """Return the rule sequence that solves a preset exercise."""
        if not isinstance(exercise, str) or exercise not in _PRESET_EXERCISES:
            raise ValueError("Unknown exercise")
        return _PRESET_EXERCISES[exercise][2]

    # {
    #   責務: [expected_expressions: 課題の開始式と目標式を返す],
    #   処理: [1: 課題名を検査する, 2: 開始式と目標式の組を返す],
    #   引数: [exercise: 課題名],
    #   戻り値: [開始式と目標式の組],
    #   エラー: [未知や型違いの課題名はValueError]
    # }
    def expected_expressions(self, exercise: str) -> tuple[Expr, Expr]:
        """Return the start expression and the target expression of an exercise."""
        if not isinstance(exercise, str) or exercise not in _PRESET_EXERCISES:
            raise ValueError("Unknown exercise")
        source, target, _ = _PRESET_EXERCISES[exercise]
        return source, target

    # {
    #   責務: [execute: 課題に規則列を適用して照合結果まで返す],
    #   処理: [1: 課題名と規則列を検査する, 2: 規則を順に適用する, 3: 目標式と照合する],
    #   引数: [exercise: 課題名, requests: 適用する規則と位置の列],
    #   戻り値: [途中式と照合結果],
    #   エラー: [未知の課題はValueError, 規則列の型が不正ならTypeError]
    # }
    def execute(
        self, exercise: str, requests: tuple[RuleRequest, ...]
    ) -> LearningTraceResult:
        """Run the requested rules and keep both the trace and its assessment."""
        if not isinstance(exercise, str) or exercise not in _PRESET_EXERCISES:
            raise ValueError("Unknown exercise")
        if not isinstance(requests, tuple) or not all(
            isinstance(request, RuleRequest) for request in requests
        ):
            raise TypeError("requests must be a tuple of RuleRequest objects")
        source, target, _ = _PRESET_EXERCISES[exercise]
        trace = execute_plan(source, requests)
        assessment = AssessLearningTraceCommand().execute(
            trace,
            expected_input=source,
            expected_output=target,
            expected_context=None,
        )
        return LearningTraceResult(trace, assessment)
