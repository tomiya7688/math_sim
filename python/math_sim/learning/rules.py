"""Exact, local expression transformations for calculation traces."""

from fractions import Fraction
from math import gcd, lcm, prod

from .expression import Expr, ExprKind, same_expression
from .trace import CalculationStep, VerificationStatus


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


# {
#   責務: [remove_identities: 指定位置の和または積から単位元を除く],
#   処理: [1: 適用位置を確認する, 2: 単位元を除く, 3: 祖先を再構築して記録する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ],
#   エラー: [不正な位置または単位元のない演算],
# }
def remove_identities(expression: Expr, path: tuple[int, ...] = ()) -> CalculationStep:
    """Remove only additive or multiplicative identities at one node."""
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
    if node.kind not in (ExprKind.ADD, ExprKind.MULTIPLY):
        raise ValueError("target must be a sum or product")
    identity = 0 if node.kind is ExprKind.ADD else 1
    remaining = tuple(
        arg
        for arg in node.args
        if not (arg.kind is ExprKind.CONSTANT and arg.value == identity)
    )
    if len(remaining) == len(node.args):
        raise ValueError("target has no identity operands")
    if not remaining:
        result = Expr.constant(identity)
    elif len(remaining) == 1:
        result = remaining[0]
    else:
        result = Expr(node.kind, args=remaining)
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    rule_id = (
        "arithmetic.remove_additive_identity"
        if identity == 0
        else "arithmetic.remove_multiplicative_identity"
    )
    explanation = "和から 0 を除く" if identity == 0 else "積から 1 を除く"
    return CalculationStep(
        rule_id, expression, result, (), explanation, expression_path=path
    )


# {
#   責務: [remove_double_negation: 指定位置の二重符号反転を除く],
#   処理: [1: 二つの二項積を確認する, 2: 元の式を戻して祖先を再構築する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象演算],
# }
def remove_double_negation(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Cancel two explicit factors of minus one at a single location."""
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
    for _ in range(2):
        if node.kind is not ExprKind.MULTIPLY or len(node.args) != 2:
            raise ValueError("target must contain two binary negations")
        left, right = node.args
        if left.kind is ExprKind.CONSTANT and left.value == -1:
            node = right
        elif right.kind is ExprKind.CONSTANT and right.value == -1:
            node = left
        else:
            raise ValueError("target must contain two binary negations")
    result = node
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.remove_double_negation",
        expression,
        result,
        (),
        "二重の符号反転を除く",
        expression_path=path,
    )


# {
#   責務: [collect_additive_constants: 指定位置の入れ子の加算定数をまとめる],
#   処理: [1: 二項和を確認する, 2: 定数を加算して祖先を再構築する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象演算],
# }
def collect_additive_constants(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Combine the trailing constants in (x + a) + b at one location."""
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
    if node.kind is not ExprKind.ADD or len(node.args) != 2:
        raise ValueError("target must be a binary sum")
    inner, last = node.args
    if (
        inner.kind is not ExprKind.ADD
        or len(inner.args) != 2
        or inner.args[1].kind is not ExprKind.CONSTANT
        or last.kind is not ExprKind.CONSTANT
    ):
        raise ValueError("target must have the form (x + a) + b with constant a and b")
    first, constant = inner.args
    result = Expr.add(
        first, Expr.constant(Fraction(constant.value) + Fraction(last.value))
    )
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.collect_additive_constants",
        expression,
        result,
        (),
        "入れ子の和の定数をまとめる",
        expression_path=path,
    )


# {
#   責務: [collect_multiplicative_constants: 指定位置の入れ子の乗算定数をまとめる],
#   処理: [1: 二項積を確認する, 2: 定数を乗算して祖先を再構築する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象演算],
# }
def collect_multiplicative_constants(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Combine trailing constants in (x * a) * b at one location."""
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
    if node.kind is not ExprKind.MULTIPLY or len(node.args) != 2:
        raise ValueError("target must be a binary product")
    inner, last = node.args
    if (
        inner.kind is not ExprKind.MULTIPLY
        or len(inner.args) != 2
        or inner.args[1].kind is not ExprKind.CONSTANT
        or last.kind is not ExprKind.CONSTANT
    ):
        raise ValueError("target must have the form (x * a) * b with constant a and b")
    first, constant = inner.args
    result = Expr.multiply(
        first, Expr.constant(Fraction(constant.value) * Fraction(last.value))
    )
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.collect_multiplicative_constants",
        expression,
        result,
        (),
        "入れ子の積の定数をまとめる",
        expression_path=path,
    )


# {
#   責務: [fold_reciprocal: 非ゼロの有理定数の逆数を計算する],
#   処理: [1: 適用位置と累乗を確認する, 2: 逆数を計算して祖先を再構築する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象演算],
# }
def fold_reciprocal(expression: Expr, path: tuple[int, ...] = ()) -> CalculationStep:
    """Evaluate a nonzero exact constant raised to minus one."""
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
    if node.kind is not ExprKind.POWER:
        raise ValueError("target must be a power")
    base, exponent = node.args
    if (
        base.kind is not ExprKind.CONSTANT
        or base.value == 0
        or exponent.kind is not ExprKind.CONSTANT
        or exponent.value != -1
    ):
        raise ValueError("target must be a nonzero constant raised to minus one")
    result = Expr.constant(1 / Fraction(base.value))
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.fold_reciprocal",
        expression,
        result,
        (),
        "非ゼロの定数の逆数を計算する",
        expression_path=path,
    )


# {
#   責務: [extract_reciprocal_sign: 逆数の底にある明示的な負号を外へ移す],
#   処理: [1: 二項積と指数を確認する, 2: 指定位置を再構築する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象演算],
# }
def extract_reciprocal_sign(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Move an explicit minus one outside a reciprocal at one location."""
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
    if node.kind is not ExprKind.POWER:
        raise ValueError("target must be a reciprocal")
    base, exponent = node.args
    if (
        exponent.kind is not ExprKind.CONSTANT
        or exponent.value != -1
        or base.kind is not ExprKind.MULTIPLY
        or len(base.args) != 2
    ):
        raise ValueError("target must be a binary product raised to minus one")
    left, right = base.args
    if left.kind is ExprKind.CONSTANT and left.value == -1:
        factor = right
    elif right.kind is ExprKind.CONSTANT and right.value == -1:
        factor = left
    else:
        raise ValueError("target must contain an explicit minus one factor")
    if factor.kind is ExprKind.CONSTANT and factor.value == 0:
        raise ValueError("reciprocal factor must be nonzero")
    result = Expr.multiply(Expr.constant(-1), Expr.power(factor, exponent))
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.extract_reciprocal_sign",
        expression,
        result,
        ("逆数の対象因子が非ゼロ",),
        "逆数の底の負号を積の外へ移す",
        verification=VerificationStatus.CONDITIONAL,
        expression_path=path,
    )


# {
#   責務: [remove_double_reciprocal: 指定位置の二重逆数を除く],
#   処理: [1: 二つの逆数を確認する, 2: 元の因子を戻して祖先を再構築する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象演算],
# }
def remove_double_reciprocal(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Cancel two explicit reciprocal powers under a nonzero condition."""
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
    for _ in range(2):
        if node.kind is not ExprKind.POWER:
            raise ValueError("target must contain two reciprocal powers")
        base, exponent = node.args
        if exponent.kind is not ExprKind.CONSTANT or exponent.value != -1:
            raise ValueError("target must contain two reciprocal powers")
        node = base
    if node.kind is ExprKind.CONSTANT and node.value == 0:
        raise ValueError("reciprocal factor must be nonzero")
    result = node
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.remove_double_reciprocal",
        expression,
        result,
        ("逆数の対象因子が非ゼロ",),
        "二重の逆数を除く",
        verification=VerificationStatus.CONDITIONAL,
        expression_path=path,
    )


# {
#   責務: [remove_subtracted_zero: 指定位置の明示的なゼロ減算を除く],
#   処理: [1: 加算と負のゼロの積を確認する, 2: 他の枝を保持してステップを記録する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象構造],
# }
def remove_subtracted_zero(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Remove an explicit subtraction of zero from a binary sum."""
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
    if node.kind is not ExprKind.ADD or len(node.args) != 2:
        raise ValueError("target must be a binary sum")
    left, right = node.args
    if right.kind is not ExprKind.MULTIPLY or len(right.args) != 2:
        raise ValueError("target must have an explicit negative zero term")
    a, b = right.args
    if not (
        a.kind is ExprKind.CONSTANT
        and b.kind is ExprKind.CONSTANT
        and ((a.value == -1 and b.value == 0) or (a.value == 0 and b.value == -1))
    ):
        raise ValueError("target must have an explicit negative zero term")
    result = left
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.remove_subtracted_zero",
        expression,
        result,
        (),
        "ゼロを引く操作を除く",
        expression_path=path,
    )


# {
#   責務: [remove_added_zero: 指定位置の明示的なゼロ加算を除く],
#   処理: [1: 二項加算とゼロを確認する, 2: 残る項を記録する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象構造],
# }
def remove_added_zero(expression: Expr, path: tuple[int, ...] = ()) -> CalculationStep:
    """Remove one explicit zero operand from a binary sum."""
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
    if node.kind is not ExprKind.ADD or len(node.args) != 2:
        raise ValueError("target must be a binary sum")
    left, right = node.args
    if right.kind is ExprKind.CONSTANT and right.value == 0:
        result = left
    elif left.kind is ExprKind.CONSTANT and left.value == 0:
        result = right
    else:
        raise ValueError("target must contain an explicit zero operand")
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.remove_added_zero",
        expression,
        result,
        (),
        "ゼロの加算を除く",
        expression_path=path,
    )


# {
#   責務: [remove_power_one: 指定位置の指数1の累乗を除く],
#   処理: [1: 累乗と指数を確認する, 2: 底を戻して祖先を再構築する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象構造],
# }
def remove_power_one(expression: Expr, path: tuple[int, ...] = ()) -> CalculationStep:
    """Remove a power with an explicit exact exponent of one."""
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
    if node.kind is not ExprKind.POWER:
        raise ValueError("target must be a power")
    base, exponent = node.args
    if exponent.kind is not ExprKind.CONSTANT or exponent.value != 1:
        raise ValueError("target must have an explicit exponent of one")
    result = base
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.remove_power_one",
        expression,
        result,
        (),
        "指数 1 の累乗を除く",
        expression_path=path,
    )


# {
#   責務: [remove_power_zero: 指定位置の指数0の累乗を除く],
#   処理: [1: 累乗と指数を確認する, 2: 非ゼロ条件を記録して祖先を再構築する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象構造],
# }
def remove_power_zero(expression: Expr, path: tuple[int, ...] = ()) -> CalculationStep:
    """Remove a power with an explicit exact exponent of zero."""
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
    if node.kind is not ExprKind.POWER:
        raise ValueError("target must be a power")
    base, exponent = node.args
    if exponent.kind is not ExprKind.CONSTANT or exponent.value != 0:
        raise ValueError("target must have an explicit exponent of zero")
    if base.kind is ExprKind.CONSTANT and base.value == 0:
        raise ValueError("power base must be nonzero")
    result = Expr.constant(1)
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.remove_power_zero",
        expression,
        result,
        ("累乗の底が非ゼロ",),
        "非ゼロの底のゼロ乗を 1 にする",
        verification=VerificationStatus.CONDITIONAL,
        expression_path=path,
    )


# {
#   責務: [remove_subtracted_self: 同一式の減算を指定位置で除く],
#   処理: [1: 二項和と負の項を確認する, 2: 同一構造を比較する, 3: 条件を記録する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象構造],
# }
def remove_subtracted_self(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Remove an explicit subtraction of the same defined expression."""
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
    if node.kind is not ExprKind.ADD or len(node.args) != 2:
        raise ValueError("target must be a binary sum")
    left, negative = node.args
    if negative.kind is not ExprKind.MULTIPLY or len(negative.args) != 2:
        raise ValueError("right operand must be an explicit negation")
    a, b = negative.args
    if a.kind is ExprKind.CONSTANT and a.value == -1:
        operand = b
    elif b.kind is ExprKind.CONSTANT and b.value == -1:
        operand = a
    else:
        raise ValueError("right operand must have an explicit minus-one factor")
    if not same_expression(left, operand):
        raise ValueError("subtracted expression must match the left operand")
    result = Expr.constant(0)
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.remove_subtracted_self",
        expression,
        result,
        ("減算対象の式が定義されている",),
        "定義された同一式の減算を 0 にする",
        verification=VerificationStatus.CONDITIONAL,
        expression_path=path,
    )


# {
#   責務: [remove_multiplied_zero: 明示的なゼロ因子を含む乗算を簡約する],
#   処理: [1: 二項積とゼロ因子を確認する, 2: 定義条件を記録して祖先を再構築する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象構造],
# }
def remove_multiplied_zero(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Remove an explicit zero factor when the other factor is defined."""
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
    if node.kind is not ExprKind.MULTIPLY or len(node.args) != 2:
        raise ValueError("target must be a binary product")
    zero_count = sum(
        arg.kind is ExprKind.CONSTANT and arg.value == 0 for arg in node.args
    )
    if zero_count != 1:
        raise ValueError("target must contain exactly one explicit zero factor")
    result = Expr.constant(0)
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.remove_multiplied_zero",
        expression,
        result,
        ("他の因子の式が定義されている",),
        "定義された因子とゼロの積を 0 にする",
        verification=VerificationStatus.CONDITIONAL,
        expression_path=path,
    )


# {
#   責務: [cancel_reciprocal_product: 同一因子とその逆数を簡約する],
#   処理: [1: 二項積と逆数を確認する, 2: 非ゼロ条件を記録する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象構造],
# }
def cancel_reciprocal_product(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Cancel a factor and its reciprocal under a nonzero condition."""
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
    if node.kind is not ExprKind.MULTIPLY or len(node.args) != 2:
        raise ValueError("target must be a binary product")
    left, right = node.args
    base = None
    for factor, reciprocal in ((left, right), (right, left)):
        if reciprocal.kind is not ExprKind.POWER:
            continue
        candidate, exponent = reciprocal.args
        if (
            exponent.kind is ExprKind.CONSTANT
            and exponent.value == -1
            and same_expression(factor, candidate)
        ):
            base = candidate
            break
    if base is None:
        raise ValueError("target must contain a factor and its explicit reciprocal")
    if base.kind is ExprKind.CONSTANT and base.value == 0:
        raise ValueError("reciprocal base must be nonzero")
    result = Expr.constant(1)
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.cancel_reciprocal_product",
        expression,
        result,
        ("共通因子が定義され、非ゼロである",),
        "非ゼロの因子とその逆数の積を 1 にする",
        verification=VerificationStatus.CONDITIONAL,
        expression_path=path,
    )


# {
#   責務: [remove_one_base_power: 明示的な底 1 の累乗を簡約する],
#   処理: [1: 底を確認する, 2: 指数の定義条件と変形を記録する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象構造],
# }
def remove_one_base_power(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Replace a power of explicit one when its exponent is defined."""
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
    if node.kind is not ExprKind.POWER:
        raise ValueError("target must be a power")
    base = node.args[0]
    if base.kind is not ExprKind.CONSTANT or base.value != 1:
        raise ValueError("target must have an explicit base of one")
    result = Expr.constant(1)
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.remove_one_base_power",
        expression,
        result,
        ("指数が定義されている",),
        "定義された指数に対する底 1 の累乗を 1 にする",
        verification=VerificationStatus.CONDITIONAL,
        expression_path=path,
    )


# {
#   責務: [remove_zero_base_positive_integer_power: 底 0 の正整数乗を簡約する],
#   処理: [1: 底と指数を確認する, 2: 指定位置を 0 に置換する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象構造],
# }
def remove_zero_base_positive_integer_power(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Replace an explicit zero raised to an exact positive integer with zero."""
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
    if node.kind is not ExprKind.POWER:
        raise ValueError("target must be a power")
    base, exponent = node.args
    if base.kind is not ExprKind.CONSTANT or base.value != 0:
        raise ValueError("target must have an explicit zero base")
    if (
        exponent.kind is not ExprKind.CONSTANT
        or exponent.value <= 0
        or exponent.value != int(exponent.value)
    ):
        raise ValueError("exponent must be an exact positive integer")
    result = Expr.constant(0)
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.remove_zero_base_positive_integer_power",
        expression,
        result,
        (),
        "正整数乗の底 0 を 0 にする",
        expression_path=path,
    )


# {
#   責務: [fold_integer_power: 有理定数の整数乗を厳密に計算する],
#   処理: [1: 底と指数と計算量を確認する, 2: 累乗を計算して祖先を再構築する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な対象または計算量の上限超過],
# }
def fold_integer_power(expression: Expr, path: tuple[int, ...] = ()) -> CalculationStep:
    """Evaluate a bounded integer power of an exact rational constant."""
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
    if node.kind is not ExprKind.POWER:
        raise ValueError("target must be a power")
    base, exponent = node.args
    if base.kind is not ExprKind.CONSTANT or exponent.kind is not ExprKind.CONSTANT:
        raise ValueError("base and exponent must be explicit constants")
    if abs(exponent.value) > 64 or exponent.value != int(exponent.value):
        raise ValueError("exponent must be an integer between -64 and 64")
    power = int(exponent.value)
    value = Fraction(base.value)
    if value == 0 and power <= 0:
        raise ValueError("zero base requires a positive exponent")
    # A lower bound rejects oversized results before exponentiation.
    if any(
        (abs(part).bit_length() - 1) * abs(power) + 1 > 4096
        for part in (value.numerator, value.denominator)
    ):
        raise ValueError("power result exceeds 4096 bits")
    result_value = value**power
    if (
        max(
            abs(result_value.numerator).bit_length(),
            result_value.denominator.bit_length(),
        )
        > 4096
    ):
        raise ValueError("power result exceeds 4096 bits")
    result = Expr.constant(result_value)
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.fold_integer_power",
        expression,
        result,
        (),
        "有理定数の整数乗を厳密に計算する",
        expression_path=path,
    )


# {
#   責務: [fold_exact_rational_power: 有理定数の非整数乗を厳密に計算する],
#   処理: [1: 指数と対象を確認する, 2: 完全な有理根を求める, 3: 指定位置を再構築する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [非有理根または計算量の上限超過],
# }
def fold_exact_rational_power(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Fold a rational power only when its real root is an exact rational."""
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
    if node.kind is not ExprKind.POWER:
        raise ValueError("target must be a power")
    base, exponent = node.args
    if base.kind is not ExprKind.CONSTANT or exponent.kind is not ExprKind.CONSTANT:
        raise ValueError("base and exponent must be explicit constants")
    degree = Fraction(exponent.value)
    if degree.denominator == 1 or abs(degree.numerator) > 64 or degree.denominator > 64:
        raise ValueError("exponent must be a bounded noninteger rational")
    value = Fraction(base.value)
    if value == 0 and degree < 0:
        raise ValueError("zero base requires a positive exponent")
    if value < 0 and degree.denominator % 2 == 0:
        raise ValueError("negative base requires an odd root")
    q = degree.denominator
    roots = []
    for part in (abs(value.numerator), value.denominator):
        # An exact root raised to the numerator must fit the result limit.
        if (part.bit_length() - 1) * abs(degree.numerator) >= 4096 * q:
            raise ValueError("power result exceeds 4096 bits")
        if part < 2:
            root = part
        else:
            root = 1 << ((part.bit_length() + q - 1) // q)
            while True:
                candidate = ((q - 1) * root + part // root ** (q - 1)) // q
                if candidate >= root:
                    break
                root = candidate
        if root**q != part:
            raise ValueError("base has no exact rational root")
        roots.append(root)
    root_value = Fraction(-roots[0] if value < 0 else roots[0], roots[1])
    result_value = root_value**degree.numerator
    if (
        max(
            abs(result_value.numerator).bit_length(),
            result_value.denominator.bit_length(),
        )
        > 4096
    ):
        raise ValueError("power result exceeds 4096 bits")
    result = Expr.constant(result_value)
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.fold_exact_rational_power",
        expression,
        result,
        (),
        "有理定数の厳密な有理根を使って累乗を計算する",
        expression_path=path,
    )


# {
#   責務: [distribute_multiplication: 和を含む二項積を和へ分配する],
#   処理: [1: 二項積と一方だけの和を確認する, 2: 各項との積へ展開する, 3: 祖先を再構築して記録する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置または対象構造],
# }
def distribute_multiplication(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Distribute one binary product whose single operand is a sum."""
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
    if node.kind is not ExprKind.MULTIPLY or len(node.args) != 2:
        raise ValueError("target must be a binary product")
    left, right = node.args
    if left.kind is ExprKind.ADD and right.kind is ExprKind.ADD:
        raise ValueError("target must contain exactly one sum operand")
    if left.kind is ExprKind.ADD:
        # (a + b) * c を a * c と b * c へ分配する
        terms = tuple(Expr.multiply(term, right) for term in left.args)
    elif right.kind is ExprKind.ADD:
        # c * (a + b) を c * a と c * b へ分配する
        terms = tuple(Expr.multiply(left, term) for term in right.args)
    else:
        raise ValueError("target must contain exactly one sum operand")
    result = Expr(ExprKind.ADD, args=terms)
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.distribute_multiplication",
        expression,
        result,
        (),
        "積を和へ分配する",
        expression_path=path,
    )


# {
#   責務: [_summand_parts: 加算の1項を係数と残りの式へ分ける],
#   処理: [1: 定数と他の因子の積か確認する, 2: 定数項を残りなしとして扱う],
#   引数: [term: 加算の1項],
#   戻り値: [係数, 残りの式, 定数の位置]
# }
def _summand_parts(term: Expr) -> tuple[Fraction, Expr | None, str | None]:
    if term.kind is ExprKind.MULTIPLY and len(term.args) == 2:
        left, right = term.args
        if left.kind is ExprKind.CONSTANT and right.kind is not ExprKind.CONSTANT:
            return Fraction(left.value), right, "left"
        if right.kind is ExprKind.CONSTANT and left.kind is not ExprKind.CONSTANT:
            return Fraction(right.value), left, "right"
    if term.kind is ExprKind.CONSTANT:
        return Fraction(term.value), None, None
    return Fraction(1), term, None


# {
#   責務: [combine_like_terms: 指定位置の和の同類項をまとめる],
#   処理: [1: 各項を係数と残りの式へ分ける, 2: 残りが同じ項の係数を足す, 3: 祖先を再構築して記録する],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置、和でない対象、同類項なし],
# }
def combine_like_terms(expression: Expr, path: tuple[int, ...] = ()) -> CalculationStep:
    """Combine summands that share the same non-constant part."""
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
    if node.kind is not ExprKind.ADD:
        raise ValueError("target must be a sum")
    # 入れ子の和は順序を保って平坦化し、和の全体で同類項をまとめられるようにする
    summands = []
    pending = [node]
    while pending:
        current = pending.pop()
        if current.kind is ExprKind.ADD:
            pending.extend(reversed(current.args))
        else:
            summands.append(current)
    if len(summands) < 2:
        raise ValueError("target must be a sum with at least two terms")
    parts = [_summand_parts(term) for term in summands]
    combined = [False] * len(parts)
    terms = []
    conditions = []
    for index, (coefficient, rest, side) in enumerate(parts):
        if combined[index]:
            continue
        if rest is None:
            # 定数だけの項は定数計算の規則へ任せ、ここではまとめない
            terms.append(summands[index])
            continue
        total = coefficient
        members = 0
        for other in range(index + 1, len(parts)):
            if combined[other]:
                continue
            other_rest = parts[other][1]
            if other_rest is None or not same_expression(rest, other_rest):
                continue
            total += parts[other][0]
            combined[other] = True
            members += 1
        if members == 0:
            terms.append(summands[index])
        elif total == 0:
            # 相殺で式が消えるため、その式が定義されていることを条件に残す
            terms.append(Expr.constant(0))
            conditions.append("相殺した式が定義されている")
        elif total == 1:
            terms.append(rest)
        elif side == "right":
            terms.append(Expr.multiply(rest, Expr.constant(total)))
        else:
            terms.append(Expr.multiply(Expr.constant(total), rest))
    if len(terms) == len(summands):
        raise ValueError("target has no like terms")
    result = terms[0] if len(terms) == 1 else Expr(ExprKind.ADD, args=tuple(terms))
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    verification = (
        VerificationStatus.CONDITIONAL if conditions else VerificationStatus.UNVERIFIED
    )
    return CalculationStep(
        "arithmetic.combine_like_terms",
        expression,
        result,
        tuple(conditions),
        "同類項をまとめる",
        verification,
        expression_path=path,
    )


# {
#   責務: [_rational_gcd: 有理数の列の最大公約数を返す],
#   処理: [1: 分子の最大公約数を求める, 2: 分母の最小公倍数を求める, 3: 商を既約分数にする],
#   引数: [values: 0 でない有理数の列],
#   戻り値: [正の最大公約数]
# }
def _rational_gcd(values: list[Fraction]) -> Fraction:
    numerator = 0
    for value in values:
        numerator = gcd(numerator, abs(value.numerator))
    denominator = 1
    for value in values:
        denominator = lcm(denominator, value.denominator)
    return Fraction(numerator, denominator)


# {
#   責務: [factor_common_constant: 指定位置の和の各項から共通の定数因数をくくり出す],
#   処理: [1: 入れ子の和を項へ平坦化する, 2: 各項の係数の最大公約数を求める, 3: 係数を割って積へまとめる],
#   引数: [expression: 入力式, path: 子ノードへの添字列],
#   戻り値: [変形ステップ], エラー: [不正な位置、和でない対象、共通因数なし],
# }
def factor_common_constant(
    expression: Expr, path: tuple[int, ...] = ()
) -> CalculationStep:
    """Factor the greatest common constant coefficient out of a sum."""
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
    if node.kind is not ExprKind.ADD:
        raise ValueError("target must be a sum")
    summands = []
    pending = [node]
    while pending:
        current = pending.pop()
        if current.kind is ExprKind.ADD:
            pending.extend(reversed(current.args))
        else:
            summands.append(current)
    if len(summands) < 2:
        raise ValueError("target must be a sum with at least two terms")
    parts = [_summand_parts(term) for term in summands]
    coefficients = [coefficient for coefficient, _, _ in parts]
    factor = _rational_gcd(coefficients)
    if factor == 0 or factor == 1:
        raise ValueError("target has no common constant factor")
    # 符号は最初に現れる 0 でない係数へ合わせる
    leading = next(value for value in coefficients if value != 0)
    if leading < 0:
        factor = -factor
    terms = []
    for coefficient, rest, side in parts:
        scaled = coefficient / factor
        if rest is None:
            terms.append(Expr.constant(scaled))
        elif scaled == 1:
            terms.append(rest)
        elif side == "right":
            terms.append(Expr.multiply(rest, Expr.constant(scaled)))
        else:
            terms.append(Expr.multiply(Expr.constant(scaled), rest))
    inner = terms[0] if len(terms) == 1 else Expr(ExprKind.ADD, args=tuple(terms))
    result = Expr.multiply(Expr.constant(factor), inner)
    for parent, index in reversed(ancestors):
        args = list(parent.args)
        args[index] = result
        result = Expr(parent.kind, parent.value, tuple(args))
    return CalculationStep(
        "arithmetic.factor_common_constant",
        expression,
        result,
        (),
        "共通の定数因数をくくり出す",
        expression_path=path,
    )
