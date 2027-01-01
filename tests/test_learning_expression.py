"""Tests for immutable exact expressions and interpretation context."""

import unittest
from dataclasses import FrozenInstanceError
from fractions import Fraction

from math_sim.learning.expression import (
    Expr,
    ExpressionContext,
    ExprKind,
    format_expression,
)


# {
#   責務: [ExpressionTests: 式と文脈の契約を検証する],
#   フィールド: [],
# }
class ExpressionTests(unittest.TestCase):
    # {
    #   責務: [test_exact_tree: 正確な式の構造を検証する],
    #   処理: [1: 有理数と演算の構造を比較する],
    #   引数: [], 戻り値: [],
    # }
    def test_exact_tree(self):
        x = Expr.symbol("x")
        half = Expr.constant(Fraction(1, 2))
        tree = Expr.add(Expr.multiply(half, x), Expr.power(x, Expr.constant(2)))
        self.assertEqual(tree.kind, ExprKind.ADD)
        self.assertEqual(tree.args[0].args[0].value, Fraction(1, 2))
        self.assertEqual(tree.args[1].args, (x, Expr.constant(2)))
        with self.assertRaises(FrozenInstanceError):
            tree.value = 3

    # {
    #   責務: [test_invalid_nodes: 不正な式を拒否する],
    #   処理: [1: 不正な入力の例外を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_invalid_nodes(self):
        for value in (True, 1.5, "2"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Expr.constant(value)
        for name in ("", "x + y", "f()", "a.b"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                Expr.symbol(name)
        with self.assertRaises(ValueError):
            Expr.add(Expr.symbol("x"))
        with self.assertRaises(TypeError):
            Expr.multiply(Expr.symbol("x"), 2)
        with self.assertRaises(ValueError):
            Expr(ExprKind.POWER, args=(Expr.symbol("x"),))
        with self.assertRaises(ValueError):
            Expr(ExprKind.SYMBOL, "x", (Expr.constant(1),))

    # {
    #   責務: [test_context: 定義域と束縛の検証を確認する],
    #   処理: [1: 有効な文脈と無効な文脈を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_context(self):
        context = ExpressionContext("real", ("x > 0",), "angular frequency", ("t",))
        self.assertEqual(context.bound_variables, ("t",))
        for kwargs in (
            {"domain": " "},
            {"domain": "real", "assumptions": ("",)},
            {"domain": "real", "bound_variables": ("t", "t")},
            {"domain": "real", "bound_variables": ("t + 1",)},
            {"domain": "real", "convention": ""},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                ExpressionContext(**kwargs)

    # {
    #   責務: [test_format_expression: 式の表記を確認する],
    #   処理: [1: 定数と記号を確認する, 2: 演算と入れ子の表記を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_format_expression(self):
        x = Expr.symbol("x")
        self.assertEqual(format_expression(Expr.constant(Fraction(1, 2))), "1/2")
        self.assertEqual(format_expression(x), "x")
        self.assertEqual(
            format_expression(Expr.add(Expr.constant(2), Expr.constant(3))), "(2 + 3)"
        )
        self.assertEqual(format_expression(Expr.power(x, Expr.constant(0))), "x^0")
        self.assertEqual(
            format_expression(
                Expr.multiply(
                    Expr.add(x, Expr.constant(1)), Expr.power(x, Expr.constant(2))
                )
            ),
            "((x + 1) * x^2)",
        )
        with self.assertRaises(TypeError):
            format_expression("x")

    # {
    #   責務: [test_format_expression_handles_deep_expressions: 深い式を再帰なしで表記する],
    #   処理: [1: 1200 段の式を作る, 2: 表記が末尾まで得られることを確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_format_expression_handles_deep_expressions(self):
        expression = Expr.symbol("x")
        for _ in range(1200):
            expression = Expr.power(expression, Expr.constant(2))
        text = format_expression(expression)
        self.assertTrue(text.startswith("("))
        self.assertTrue(text.endswith(")^2"))
        self.assertEqual(text.count("^2"), 1200)
        self.assertGreater(len(text), 1200)

    # {
    #   責務: [test_format_expression_keeps_association: 括弧の曖昧さを残さない],
    #   処理: [1: 累乗の入れ子を区別する, 2: 負数と分数に括弧を付ける],
    #   引数: [], 戻り値: [],
    # }
    def test_format_expression_keeps_association(self):
        x = Expr.symbol("x")
        left = Expr.power(Expr.power(x, Expr.constant(2)), Expr.constant(3))
        right = Expr.power(x, Expr.power(Expr.constant(2), Expr.constant(3)))
        self.assertEqual(format_expression(left), "(x^2)^3")
        self.assertEqual(format_expression(right), "x^(2^3)")
        negative = Expr.power(Expr.constant(-2), Expr.constant(2))
        self.assertEqual(format_expression(negative), "(-2)^2")
        half = Expr.power(Expr.constant(Fraction(1, 2)), Expr.constant(2))
        self.assertEqual(format_expression(half), "(1/2)^2")
        negative_half = Expr.power(Expr.constant(Fraction(-1, 2)), Expr.constant(2))
        self.assertEqual(format_expression(negative_half), "(-1/2)^2")
        self.assertEqual(
            format_expression(Expr.multiply(Expr.constant(-1), x)), "((-1) * x)"
        )
        self.assertEqual(format_expression(Expr.power(x, Expr.constant(0))), "x^0")


if __name__ == "__main__":
    unittest.main()
