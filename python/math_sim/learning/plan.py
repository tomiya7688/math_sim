"""Execute an explicit sequence of supported calculation rules."""

from collections import deque
from dataclasses import dataclass

from .expression import Expr, ExpressionContext, same_expression
from .rules import (
    cancel_reciprocal_product,
    collect_additive_constants,
    combine_like_terms,
    collect_multiplicative_constants,
    distribute_multiplication,
    extract_reciprocal_sign,
    factor_common_constant,
    fold_constants,
    fold_exact_rational_power,
    fold_integer_power,
    fold_reciprocal,
    remove_added_zero,
    remove_double_negation,
    remove_double_reciprocal,
    remove_identities,
    remove_multiplied_zero,
    remove_one_base_power,
    remove_power_one,
    remove_power_zero,
    remove_subtracted_self,
    remove_subtracted_zero,
    remove_zero_base_positive_integer_power,
)
from .trace import CalculationTrace

_RULES = {
    "arithmetic.fold_reciprocal": fold_reciprocal,
    "arithmetic.extract_reciprocal_sign": extract_reciprocal_sign,
    "arithmetic.remove_double_reciprocal": remove_double_reciprocal,
    "arithmetic.cancel_reciprocal_product": cancel_reciprocal_product,
    "arithmetic.collect_additive_constants": collect_additive_constants,
    "arithmetic.collect_multiplicative_constants": collect_multiplicative_constants,
    "arithmetic.remove_double_negation": remove_double_negation,
    "arithmetic.remove_additive_identity": remove_identities,
    "arithmetic.remove_multiplicative_identity": remove_identities,
    "arithmetic.remove_added_zero": remove_added_zero,
    "arithmetic.remove_one_base_power": remove_one_base_power,
    "arithmetic.remove_power_one": remove_power_one,
    "arithmetic.remove_power_zero": remove_power_zero,
    "arithmetic.remove_multiplied_zero": remove_multiplied_zero,
    "arithmetic.remove_zero_base_positive_integer_power": remove_zero_base_positive_integer_power,
    "arithmetic.remove_subtracted_self": remove_subtracted_self,
    "arithmetic.distribute_multiplication": distribute_multiplication,
    "arithmetic.combine_like_terms": combine_like_terms,
    "arithmetic.factor_common_constant": factor_common_constant,
    "arithmetic.remove_subtracted_zero": remove_subtracted_zero,
    "arithmetic.add_constants": fold_constants,
    "arithmetic.multiply_constants": fold_constants,
    "arithmetic.fold_integer_power": fold_integer_power,
    "arithmetic.fold_exact_rational_power": fold_exact_rational_power,
}
_MAX_STEPS = 64
_MAX_HINT_NODES = 64
_MAX_HINT_DEPTH = 32
_MAX_HINTS = 32
_UNSPECIFIED_CONTEXT = object()


# {
#   責務: [available_rules: 適用できる規則 ID を定義順に返す],
#   処理: [1: 規則表のキーを定義順に取り出す],
#   引数: [],
#   戻り値: [規則 ID の列]
# }
def available_rules() -> tuple[str, ...]:
    """List the rule identifiers that execute_plan accepts."""
    return tuple(_RULES)


# {
#   責務: [RuleRequest: 適用する規則と位置を保持する],
#   フィールド: [rule_id: 規則識別子, path: 現在の式内の位置]
# }
@dataclass(frozen=True)
class RuleRequest:
    """Identify a supported rule and its path in the current expression."""

    rule_id: str
    path: tuple[int, ...] = ()

    # {
    #   責務: [__post_init__: 規則と位置の形式を検査する],
    #   処理: [1: 規則 ID を確認する, 2: 位置の添字を確認する],
    #   引数: [],
    #   戻り値: [],
    #   エラー: [不正な規則または位置]
    # }
    def __post_init__(self) -> None:
        if not isinstance(self.rule_id, str) or self.rule_id not in _RULES:
            raise ValueError("unsupported rule_id")
        if not isinstance(self.path, tuple) or not all(
            type(index) is int and index >= 0 for index in self.path
        ):
            raise ValueError("path must contain nonnegative integer indices")


# {
#   責務: [applicable_steps: 現在の式に適用できる規則と位置を列挙する],
#   処理: [1: 式のノードを位置付きで走査する, 2: 各規則を試して成功した組を集める, 3: 重複を除いて上限まで返す],
#   引数: [expression: 現在の式],
#   戻り値: [適用できる規則要求の列],
#   エラー: [式でなければTypeError]
# }
def applicable_steps(expression: Expr) -> tuple[RuleRequest, ...]:
    """List the rule requests that can be applied to an expression."""
    if not isinstance(expression, Expr):
        raise TypeError("expression must be an Expr")
    hints = []
    seen = set()
    pending = [(expression, ())]
    visited = 0
    while pending and visited < _MAX_HINT_NODES and len(hints) < _MAX_HINTS:
        node, path = pending.pop()
        visited += 1
        if len(path) < _MAX_HINT_DEPTH:
            pending.extend(
                (child, path + (index,))
                for index, child in reversed(list(enumerate(node.args)))
            )
        for rule in _RULES.values():
            try:
                step = rule(expression, path)
            except (ValueError, TypeError, RecursionError):
                continue
            if step.rule_id not in _RULES:
                continue
            key = (step.rule_id, path)
            if key in seen:
                continue
            seen.add(key)
            hints.append(RuleRequest(step.rule_id, path))
            if len(hints) >= _MAX_HINTS:
                break
    return tuple(hints)


# {
#   責務: [shortest_plan: 現在の式から目標式へ至る最短の規則列を探す],
#   処理: [1: 幅優先で式を展開する, 2: 目標式に一致したら経路を返す, 3: 深さと状態数の上限で打ち切る],
#   引数: [expression: 開始式, target: 目標式, max_depth: 探索する深さの上限, max_states: 展開する状態数の上限],
#   戻り値: [規則要求の列。一致する経路が無ければNone],
#   エラー: [式でない入力はTypeError、上限が正の整数でなければValueError]
# }
def shortest_plan(
    expression: Expr,
    target: Expr,
    *,
    max_depth: int = 4,
    max_states: int = 64,
) -> tuple[RuleRequest, ...] | None:
    """Search the shortest rule sequence from an expression to a target."""
    if not isinstance(expression, Expr) or not isinstance(target, Expr):
        raise TypeError("expression and target must be Expr objects")
    if not isinstance(max_depth, int) or isinstance(max_depth, bool) or max_depth < 1:
        raise ValueError("max_depth must be a positive integer")
    if (
        not isinstance(max_states, int)
        or isinstance(max_states, bool)
        or max_states < 1
    ):
        raise ValueError("max_states must be a positive integer")
    if same_expression(expression, target):
        return ()
    queue = deque([(expression, ())])
    expanded = 1
    while queue and expanded < max_states:
        current, plan = queue.popleft()
        if len(plan) >= max_depth:
            continue
        for hint in applicable_steps(current):
            if hint in plan:
                # 同じ規則と位置の繰り返しは経路を冗長にするため除く
                continue
            step = _RULES[hint.rule_id](current, hint.path)
            if step.rule_id != hint.rule_id:
                continue
            following = step.output_expr
            next_plan = plan + (hint,)
            if same_expression(following, target):
                return next_plan
            expanded += 1
            if expanded >= max_states:
                break
            queue.append((following, next_plan))
    return None


# {
#   責務: [execute_plan: 指定された規則を順番に適用してトレースを作る],
#   処理: [1: 入力を検査する, 2: 更新後の式へ規則を適用する, 3: 連続したステップを返す],
#   引数: [expression: 初期式, requests: 規則と位置の列, context: 式の解釈条件],
#   戻り値: [トレース], エラー: [未対応の規則または適用できない位置]
# }
def execute_plan(
    expression: Expr,
    requests: tuple[RuleRequest, ...],
    context: ExpressionContext | None = None,
) -> CalculationTrace:
    """Apply requested rules in order, using each preceding step's output."""
    if not isinstance(expression, Expr):
        raise TypeError("expression must be an Expr")
    if not isinstance(requests, tuple) or not all(
        isinstance(request, RuleRequest) for request in requests
    ):
        raise TypeError("requests must be a tuple of RuleRequest objects")
    if not 1 <= len(requests) <= _MAX_STEPS:
        raise ValueError("a plan must contain between 1 and 64 requests")
    if context is not None and not isinstance(context, ExpressionContext):
        raise TypeError("context must be an ExpressionContext or None")
    steps = []
    current = expression
    for request in requests:
        step = _RULES[request.rule_id](current, request.path)
        if step.rule_id != request.rule_id:
            raise ValueError("requested rule does not match the target operation")
        steps.append(step)
        current = step.output_expr
    return CalculationTrace(tuple(steps), context)


# {
#   責務: [validate_trace_replay: 規則の再実行で変形と条件を照合する],
#   処理: [1: 各規則を入力式と位置に再適用する, 2: 出力と条件を照合する],
#   引数: [trace: 照合するトレース, expected_input: 期待する初期式, expected_output: 期待する最終式, expected_context: 期待する解釈条件],
#   戻り値: [], エラー: [未対応規則または照合不一致]
# }
def validate_trace_replay(
    trace: CalculationTrace,
    *,
    expected_input: Expr | None = None,
    expected_output: Expr | None = None,
    expected_context: ExpressionContext | None | object = _UNSPECIFIED_CONTEXT,
) -> None:
    """Check transformations and optional endpoint and interpretation anchors."""
    if not isinstance(trace, CalculationTrace):
        raise TypeError("trace must be a CalculationTrace")
    if expected_context is not _UNSPECIFIED_CONTEXT:
        if expected_context is not None and not isinstance(
            expected_context, ExpressionContext
        ):
            raise TypeError("expected_context must be an ExpressionContext or None")
        if trace.context != expected_context:
            raise ValueError("trace context does not match expected context")
    if len(trace.steps) > _MAX_STEPS:
        raise ValueError("a trace must contain at most 64 steps")
    for name, expected, actual in (
        ("input", expected_input, trace.steps[0].input_expr),
        ("output", expected_output, trace.steps[-1].output_expr),
    ):
        if expected is not None:
            if not isinstance(expected, Expr):
                raise TypeError(f"expected_{name} must be an Expr or None")
            if not same_expression(expected, actual):
                raise ValueError(f"trace {name} does not match expected expression")
    for index, step in enumerate(trace.steps):
        rule = _RULES.get(step.rule_id)
        if rule is None:
            raise ValueError(f"unsupported rule at step {index}")
        try:
            replayed = rule(step.input_expr, step.expression_path)
        except ValueError as exc:
            raise ValueError(f"rule cannot be replayed at step {index}") from exc
        if (
            replayed.rule_id != step.rule_id
            or not same_expression(replayed.output_expr, step.output_expr)
            or replayed.conditions != step.conditions
            or replayed.verification != step.verification
        ):
            raise ValueError(f"replayed rule differs at step {index}")
