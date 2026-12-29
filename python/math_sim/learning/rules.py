"""Exact, local expression transformations for calculation traces."""

from fractions import Fraction
from math import prod

from .expression import Expr, ExprKind
from .trace import CalculationStep


# {
#   責務: [fold_constants: 指定位置の定数加算または乗算を厳密に計算する],
#   処理: [1: 適用位置を確認する, 2: 定数を計算する, 3: 祖先を再構築して記録する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ],
#   エラー: [不正な位置または対象演算],
# }
def fold_constants(expression: Expr, path: tuple[int, ...] = ()) -> CalculationStep:
    """Fold one sum or product whose immediate operands are exact constants."""
    if not isinstance(expression, Expr):
        raise TypeError("expression must be an Expr")
    if not isinstance(path, tuple) or not all(type(i) is int and i >= 0 for i in path):
        raise ValueError("path must contain nonnegative integer indices")
    node = expression
    ancestors = []
    for index in path:
        if index >= len(node.args):
            raise ValueError("path does not identify an expression")
        ancestors.append((node, index))
        node = node.args[index]
    if node.kind not in (ExprKind.ADD, ExprKind.MULTIPLY) or any(
        arg.kind is not ExprKind.CONSTANT for arg in node.args
    ):
        raise ValueError("target must be a sum or product of constants")
    values = [Fraction(arg.value) for arg in node.args]
    if node.kind is ExprKind.ADD:
        value = sum(values, Fraction(0))
        rule_id = "arithmetic.add_constants"
        explanation = "定数の和を厳密に計算する"
    else:
        value = prod(values, start=Fraction(1))
        rule_id = "arithmetic.multiply_constants"
        explanation = "定数の積を厳密に計算する"
    result = Expr.constant(value)
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        rule_id, expression, result, (), explanation, expression_path=path
    )
