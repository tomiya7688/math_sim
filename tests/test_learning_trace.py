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


if __name__ == "__main__":
    unittest.main()
