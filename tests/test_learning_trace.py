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


# {
#   責務: [LocalCollectionTraceTests: 定数の局所集約とトレースを検証する],
#   フィールド: [],
# }
class LocalCollectionTraceTests(unittest.TestCase):
    # {
    #   責務: [test_exact_collection_in_context: 有理数の集約と文脈を保持する],
    #   処理: [1: 共有ノードの片側だけを変形する, 2: 後続ステップを連結する],
    #   引数: [], 戻り値: [],
    # }
    def test_exact_collection_in_context(self):
        from fractions import Fraction

        from math_sim.learning.rules import collect_additive_constants

        x = Expr.symbol("x")
        shared = Expr.add(
            Expr.add(x, Expr.constant(Fraction(1, 3))), Expr.constant(Fraction(1, 2))
        )
        original = Expr.multiply(shared, shared)
        step = collect_additive_constants(original, (0,))
        expected = Expr.add(x, Expr.constant(Fraction(5, 6)))
        self.assertEqual(step.output_expr.args[0], expected)
        self.assertIs(step.output_expr.args[1], shared)
        self.assertIs(step.input_expr, original)
        self.assertEqual(step.expression_path, (0,))
        self.assertEqual(step.rule_id, "arithmetic.collect_additive_constants")
        self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)
        context = ExpressionContext("real", ("x is real",), bound_variables=("x",))
        second = collect_additive_constants(step.output_expr, (1,))
        trace = CalculationTrace((step, second), context)
        self.assertIs(trace.context, context)
        self.assertEqual(trace.steps[-1].output_expr, Expr.multiply(expected, expected))

    # {
    #   責務: [test_zero_and_constant_base: ゼロと定数の基底を保持する],
    #   処理: [1: 合算結果がゼロとなる式を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_zero_and_constant_base(self):
        from math_sim.learning.rules import collect_additive_constants

        for base in (Expr.symbol("x"), Expr.constant(7)):
            source = Expr.add(Expr.add(base, Expr.constant(2)), Expr.constant(-2))
            with self.subTest(base=base):
                self.assertEqual(
                    collect_additive_constants(source).output_expr,
                    Expr.add(base, Expr.constant(0)),
                )

    # {
    #   責務: [test_rejected_shapes_and_paths: 対象外の形と位置を拒否する],
    #   処理: [1: 順序を変えた式と不正な位置を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_rejected_shapes_and_paths(self):
        from math_sim.learning.rules import collect_additive_constants

        x, a, b = Expr.symbol("x"), Expr.constant(2), Expr.constant(3)
        for source in (
            x,
            Expr.add(x, a),
            Expr.add(b, Expr.add(x, a)),
            Expr.add(Expr.add(a, x), b),
            Expr.add(Expr.add(x, a, b), b),
            Expr.add(Expr.add(x, a), b, a),
            Expr.multiply(Expr.multiply(x, a), b),
            Expr.add(Expr.add(x, x), b),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                collect_additive_constants(source)
        for path in ((-1,), (True,), (9,), [0], (0, 0)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                collect_additive_constants(x, path)
        with self.assertRaises(TypeError):
            collect_additive_constants("x")


if __name__ == "__main__":
    unittest.main()
