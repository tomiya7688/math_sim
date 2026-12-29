"""Exact arithmetic rules that produce calculation records."""

from fractions import Fraction

from .expression import Expr, ExprKind
from .trace import CalculationStep


# {
#   責務: [
#     fold_constants: 定数だけの加算または乗算を計算して記録する
#   ],
#   処理: [
#     1: 対象の演算と引数を検査する,
#     2: 有理数で計算する,
#     3: 変形の記録を返す
#   ],
#   引数: [
#     expression: 定数演算の式
#   ],
#   戻り値: [
#     step: 変形前後の式を含む記録
#   ],
#   エラー: [対象外の式]
# }
def fold_constants(expression: Expr) -> CalculationStep:
    """Evaluate a sum or product of exact constants at the root."""
    if not isinstance(expression, Expr):
        raise TypeError("expression must be an Expr")
    if expression.kind not in (ExprKind.ADD, ExprKind.MULTIPLY) or any(
        arg.kind is not ExprKind.CONSTANT for arg in expression.args
    ):
        raise ValueError("expected a sum or product of constants")
    values = [Fraction(arg.value) for arg in expression.args]
    if expression.kind is ExprKind.ADD:
        result = sum(values, Fraction(0))
        rule_id = "arithmetic.add_constants"
        explanation = "定数を加算する"
    else:
        result = Fraction(1)
        for value in values:
            result *= value
        rule_id = "arithmetic.multiply_constants"
        explanation = "定数を乗算する"
    return CalculationStep(rule_id, expression, Expr.constant(result), (), explanation)
