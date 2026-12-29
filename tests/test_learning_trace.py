"""Tests for structural continuity and verification metadata in traces."""

import unittest
from dataclasses import FrozenInstanceError

from math_sim.learning.expression import Expr, ExpressionContext
from math_sim.learning.trace import (
    CalculationStep,
    CalculationTrace,
    VerificationStatus,
)


# {
#   責務: [CalculationTraceTests: 計算トレースの契約を検証する],
#   フィールド: [],
# }
class CalculationTraceTests(unittest.TestCase):
    # {
    #   責務: [test_continuity: 連続する変形と文脈を保持する],
    #   処理: [1: 変形を組み立てて連続性を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_continuity(self):
        x = Expr.symbol("x")
        original = Expr.add(x, x)
        result = Expr.multiply(Expr.constant(2), x)
        first = CalculationStep("collect", original, result, (), "同類項をまとめる")
        second = CalculationStep(
            "identity",
            result,
            result,
            ("x is real",),
            "条件を確認する",
            VerificationStatus.CONDITIONAL,
        )
        context = ExpressionContext("real")
        trace = CalculationTrace((first, second), context)
        self.assertEqual(trace.steps[0].verification, VerificationStatus.UNVERIFIED)
        self.assertEqual(trace.context, context)
        with self.assertRaises(FrozenInstanceError):
            trace.steps = ()
        with self.assertRaises(ValueError):
            CalculationTrace((second, first))

    # {
    #   責務: [test_invalid_steps: 不正な変形メタデータを拒否する],
    #   処理: [1: 空欄と不正な検証状態を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_invalid_steps(self):
        x = Expr.symbol("x")
        for rule, conditions, explanation in (
            ("", (), "説明"),
            ("rule", ("",), "説明"),
            ("rule", (), " "),
        ):
            with (
                self.subTest(rule=rule, conditions=conditions),
                self.assertRaises(ValueError),
            ):
                CalculationStep(rule, x, x, conditions, explanation)
        with self.assertRaises(ValueError):
            CalculationStep("rule", x, x, (), "説明", VerificationStatus.CONDITIONAL)
        with self.assertRaises(TypeError):
            CalculationStep("rule", x, x, (), "説明", "verified")
        with self.assertRaises(TypeError):
            CalculationStep("rule", x, "x", (), "説明")

    # {
    #   責務: [test_invalid_traces: 空または不正なトレースを拒否する],
    #   処理: [1: 型と空入力を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_invalid_traces(self):
        with self.assertRaises(ValueError):
            CalculationTrace(())
        with self.assertRaises(TypeError):
            CalculationTrace(("step",))
        step = CalculationStep("rule", Expr.symbol("x"), Expr.symbol("x"), (), "説明")
        with self.assertRaises(TypeError):
            CalculationTrace((step,), "real")

    # {
    #   責務: [test_deep_and_shared_expressions: 深い式と共有ノードを比較する],
    #   処理: [1: 別々に構築した式の連続性を検査する],
    #   引数: [], 戻り値: []
    # }
    def test_deep_and_shared_expressions(self):
        a, b = Expr.symbol("x"), Expr.symbol("x")
        for _ in range(1200):
            a, b = Expr.power(a, Expr.constant(2)), Expr.power(b, Expr.constant(2))
        first = CalculationStep("first", a, a, (), "説明")
        second = CalculationStep("second", b, b, (), "説明")
        CalculationTrace((first, second))
        a, b = Expr.symbol("x"), Expr.symbol("x")
        for _ in range(30):
            a, b = Expr.add(a, a), Expr.add(b, b)
        first = CalculationStep("first", a, a, (), "説明")
        second = CalculationStep("second", b, b, (), "説明")
        CalculationTrace((first, second))
        with self.assertRaises(ValueError):
            CalculationTrace(
                (first, CalculationStep("other", Expr.symbol("y"), b, (), "説明"))
            )


if __name__ == "__main__":
    unittest.main()
