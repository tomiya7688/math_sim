"""Tests for exact constant folding."""

import unittest
from fractions import Fraction

from math_sim.learning.expression import Expr
from math_sim.learning.rules import fold_constants
from math_sim.learning.trace import VerificationStatus


# {
#   責務: [ConstantFoldingTests: 定数演算の結果と拒否条件を検査する],
#   フィールド: []
# }
class ConstantFoldingTests(unittest.TestCase):
    # {
    #   責務: [test_exact_arithmetic: 有理数の演算と記録を確認する],
    #   処理: [1: 加算と乗算の結果を比較する],
    #   引数: [], 戻り値: []
    # }
    def test_exact_arithmetic(self):
        a, b = Expr.constant(Fraction(1, 3)), Expr.constant(Fraction(1, 2))
        for expr, expected, rule in (
            (Expr.add(a, b), Fraction(5, 6), "arithmetic.add_constants"),
            (Expr.multiply(a, b), Fraction(1, 6), "arithmetic.multiply_constants"),
        ):
            with self.subTest(rule=rule):
                step = fold_constants(expr)
                self.assertEqual(step.input_expr, expr)
                self.assertEqual(step.output_expr, Expr.constant(expected))
                self.assertEqual(step.rule_id, rule)
                self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)

    # {
    #   責務: [test_reject_unsupported: 対象外の式を拒否する],
    #   処理: [1: 変数とべきの入力を確認する],
    #   引数: [], 戻り値: []
    # }
    def test_reject_unsupported(self):
        x = Expr.symbol("x")
        for expr in (x, Expr.add(x, Expr.constant(1)), Expr.power(x, Expr.constant(2))):
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                fold_constants(expr)
        with self.assertRaises(TypeError):
            fold_constants("1+2")
