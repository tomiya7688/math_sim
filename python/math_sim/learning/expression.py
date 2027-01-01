"""Immutable mathematical expressions and their interpretation context."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from fractions import Fraction


# {
#   責務: [
#     ExprKind: 式ノードの演算種別を定義する
#   ],
#   フィールド: [
#     各値: 対応する演算種別
#   ]
# }
class ExprKind(str, Enum):
    """Supported expression node operations."""

    CONSTANT = "constant"
    SYMBOL = "symbol"
    ADD = "add"
    MULTIPLY = "multiply"
    POWER = "power"


# {
#   責務: [
#     Expr: 数式を不変の木として保持する
#   ],
#   フィールド: [
#     kind: 演算種別, value: 定数または記号, args: 子ノード
#   ]
# }
@dataclass(frozen=True)
class Expr:
    """An exact, immutable expression tree without executable input."""

    kind: ExprKind
    value: int | Fraction | str | None = None
    args: tuple[Expr, ...] = ()

    # {
    #   責務: [
    #     __post_init__: ノードの構造を検証する
    #   ],
    #   処理: [
    #     1: 型と演算種別を確認する,
    #     2: 値と引数の制約を確認する,
    #   ],
    #   引数: [self: 検証するノード],
    #   戻り値: []
    # }
    def __post_init__(self) -> None:
        if not isinstance(self.kind, ExprKind):
            raise TypeError("kind must be an ExprKind")
        if not isinstance(self.args, tuple) or not all(
            isinstance(arg, Expr) for arg in self.args
        ):
            raise TypeError("args must be a tuple of expressions")
        if self.kind is ExprKind.CONSTANT:
            if (
                isinstance(self.value, bool)
                or not isinstance(self.value, (int, Fraction))
                or self.args
            ):
                raise ValueError("constant requires an exact number and no arguments")
        elif self.kind is ExprKind.SYMBOL:
            if (
                not isinstance(self.value, str)
                or not self.value.isidentifier()
                or self.args
            ):
                raise ValueError("symbol requires an identifier and no arguments")
        else:
            if self.value is not None:
                raise ValueError("operation cannot have a value")
            if self.kind is ExprKind.POWER and len(self.args) != 2:
                raise ValueError("power requires a base and exponent")
            if self.kind in (ExprKind.ADD, ExprKind.MULTIPLY) and len(self.args) < 2:
                raise ValueError(
                    "addition and multiplication require at least two operands"
                )

    # {
    #   責務: [
    #     constant: 厳密な数値定数を作る
    #   ],
    #   処理: [
    #     1: 定数ノードを構築する
    #   ],
    #   引数: [value: 整数または有理数],
    #   戻り値: [result: 定数ノード]
    # }
    @classmethod
    def constant(cls, value: int | Fraction) -> Expr:
        """Create an exact numeric constant."""
        return cls(ExprKind.CONSTANT, value)

    # {
    #   責務: [
    #     symbol: 変数を表すノードを作る
    #   ],
    #   処理: [
    #     1: 記号ノードを構築する
    #   ],
    #   引数: [name: 変数名],
    #   戻り値: [result: 記号ノード]
    # }
    @classmethod
    def symbol(cls, name: str) -> Expr:
        """Create a named variable."""
        return cls(ExprKind.SYMBOL, name)

    # {
    #   責務: [
    #     add: 和のノードを作る
    #   ],
    #   処理: [
    #     1: 順序を保って加算ノードを構築する
    #   ],
    #   引数: [args: 加算する式],
    #   戻り値: [result: 加算ノード]
    # }
    @classmethod
    def add(cls, *args: Expr) -> Expr:
        """Create a sum in the supplied operand order."""
        return cls(ExprKind.ADD, args=args)

    # {
    #   責務: [
    #     multiply: 積のノードを作る
    #   ],
    #   処理: [
    #     1: 順序を保って乗算ノードを構築する
    #   ],
    #   引数: [args: 乗算する式],
    #   戻り値: [result: 乗算ノード]
    # }
    @classmethod
    def multiply(cls, *args: Expr) -> Expr:
        """Create a product in the supplied operand order."""
        return cls(ExprKind.MULTIPLY, args=args)

    # {
    #   責務: [
    #     power: 累乗のノードを作る
    #   ],
    #   処理: [
    #     1: 底と指数からノードを構築する
    #   ],
    #   引数: [base: 底, exponent: 指数],
    #   戻り値: [result: 累乗ノード]
    # }
    @classmethod
    def power(cls, base: Expr, exponent: Expr) -> Expr:
        """Create a power expression."""
        return cls(ExprKind.POWER, args=(base, exponent))


# {
#   責務: [
#     ExpressionContext: 式の解釈条件を保持する
#   ],
#   フィールド: [
#     domain: 定義域, assumptions: 仮定, convention: 変換規約, bound_variables: 束縛変数
#   ]
# }
@dataclass(frozen=True)
class ExpressionContext:
    """Record the domain, assumptions, convention and bound variable names."""

    domain: str
    assumptions: tuple[str, ...] = ()
    convention: str | None = None
    bound_variables: tuple[str, ...] = ()

    # {
    #   責務: [
    #     __post_init__: 解釈条件の構造を検証する
    #   ],
    #   処理: [
    #     1: 定義域と規約を確認する,
    #     2: 仮定と束縛変数を確認する,
    #   ],
    #   引数: [self: 解釈条件],
    #   戻り値: []
    # }
    def __post_init__(self) -> None:
        if not isinstance(self.domain, str) or not self.domain.strip():
            raise ValueError("domain must be a nonempty string")
        if self.convention is not None and (
            not isinstance(self.convention, str) or not self.convention.strip()
        ):
            raise ValueError("convention must be a nonempty string or None")
        if not isinstance(self.assumptions, tuple) or not all(
            isinstance(item, str) and item.strip() for item in self.assumptions
        ):
            raise ValueError("assumptions must be a tuple of nonempty strings")
        if not isinstance(self.bound_variables, tuple) or not all(
            isinstance(item, str) and item.isidentifier()
            for item in self.bound_variables
        ):
            raise ValueError("bound variables must be a tuple of identifiers")
        if len(set(self.bound_variables)) != len(self.bound_variables):
            raise ValueError("bound variables must be unique")


# {
#   責務: [same_expression: 式の構造を反復的に比較する],
#   処理: [1: 比較待ちのノード対を取り出す, 2: 比較済みの対を除外する, 3: 子ノードを比較する],
#   引数: [left: 左の式, right: 右の式],
#   戻り値: [同じ構造なら真]
# }
def same_expression(left: Expr, right: Expr) -> bool:
    """Compare expression structures without recursive or repeated DAG traversal."""
    pending = [(left, right)]
    seen: set[tuple[int, int]] = set()
    while pending:
        a, b = pending.pop()
        pair = (id(a), id(b))
        if a is b or pair in seen:
            continue
        if a.kind != b.kind or a.value != b.value or len(a.args) != len(b.args):
            return False
        seen.add(pair)
        pending.extend(zip(a.args, b.args))
    return True


# {
#   責務: [format_expression: 式を読みやすい一行の表記にする],
#   処理: [1: 定数と記号をそのまま表記する, 2: 演算を子の表記から組み立てる],
#   引数: [expression: 表記する式],
#   戻り値: [式の表記], エラー: [式でない入力はTypeError]
# }
def format_expression(expression: Expr) -> str:
    """Render an expression tree as one readable line.

    The walk is iterative, so expression depth does not consume the Python call
    stack. The returned text is proportional to the expression size and is not
    bounded here; callers that display it are responsible for their own limits.
    """
    if not isinstance(expression, Expr):
        raise TypeError("expression must be an Expr")
    pending = [(expression, False)]
    rendered: list[str] = []
    while pending:
        node, expanded = pending.pop()
        if node.kind is ExprKind.CONSTANT or node.kind is ExprKind.SYMBOL:
            rendered.append(str(node.value))
        elif not expanded:
            # 子を左から評価できるよう逆順に積む
            pending.append((node, True))
            pending.extend((child, False) for child in reversed(node.args))
        elif node.kind is ExprKind.POWER:
            exponent = rendered.pop()
            base = rendered.pop()
            base_node, exponent_node = node.args
            rendered.append(
                f"{_operand_text(base, base_node, ExprKind.POWER)}"
                f"^{_operand_text(exponent, exponent_node, ExprKind.POWER)}"
            )
        elif node.kind is ExprKind.ADD:
            parts = [rendered.pop() for _ in node.args][::-1]
            rendered.append("(" + " + ".join(parts) + ")")
        else:
            parts = [rendered.pop() for _ in node.args][::-1]
            parts = [
                _operand_text(text, child, ExprKind.MULTIPLY)
                for text, child in zip(parts, node.args)
            ]
            rendered.append("(" + " * ".join(parts) + ")")
    return rendered[0]


# {
#   責務: [_operand_text: 結合の曖昧さを避ける括弧を子の表記に足す],
#   処理: [1: 累乗の累乗に括弧を付ける, 2: 負数と分数の定数に括弧を付ける],
#   引数: [text: 子の表記, node: 子の式, parent_kind: 親の演算種別],
#   戻り値: [括弧を補った表記]
# }
def _operand_text(text: str, node: Expr, parent_kind: ExprKind) -> str:
    if node.kind is ExprKind.POWER:
        # (x^2)^3 と x^(2^3) を区別する
        return f"({text})" if parent_kind is ExprKind.POWER else text
    if node.kind is ExprKind.CONSTANT and parent_kind in (
        ExprKind.POWER,
        ExprKind.MULTIPLY,
    ):
        value = node.value
        if isinstance(value, Fraction):
            if value.denominator != 1 or value < 0:
                return f"({text})"
        elif value < 0:
            return f"({text})"
    return text
