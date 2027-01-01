"""Tests for exact constant folding."""

import unittest
from fractions import Fraction

from math_sim.learning.expression import Expr
from math_sim.learning.rules import (
    collect_multiplicative_constants,
    fold_constants,
    remove_double_negation,
)
from math_sim.learning.trace import CalculationTrace, VerificationStatus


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


# {
#   責務: [LocalConstantFoldTests: 定数畳み込みを検証する],
#   フィールド: [],
# }
class LocalConstantFoldTests(unittest.TestCase):
    # {
    #   責務: [test_nested_path: 指定位置のみ変形し記録を連結する],
    #   処理: [1: 共有された子の片方を変形する],
    #   引数: [], 戻り値: [],
    # }
    def test_nested_path(self):
        shared = Expr.add(Expr.constant(2), Expr.constant(3))
        original = Expr.multiply(shared, shared)
        first = fold_constants(original, (0,))
        second = fold_constants(first.output_expr, (1,))
        self.assertEqual(first.output_expr.args[0], Expr.constant(5))
        self.assertEqual(
            second.output_expr, Expr.multiply(Expr.constant(5), Expr.constant(5))
        )
        self.assertIs(first.output_expr.args[1], shared)
        self.assertEqual(first.expression_path, (0,))
        self.assertEqual(original.args, (shared, shared))
        CalculationTrace((first, second))

    # {
    #   責務: [test_invalid_targets: 不正な位置と対象を拒否する],
    #   処理: [1: 添字と演算の制約を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_invalid_targets(self):
        expression = Expr.add(Expr.symbol("x"), Expr.constant(1))
        for path in ((), (2,), (-1,), (True,), [0], (0, 0)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                fold_constants(expression, path)
        with self.assertRaises(ValueError):
            fold_constants(Expr.power(Expr.constant(2), Expr.constant(3)))
        with self.assertRaises(TypeError):
            fold_constants("x")


class DoubleNegationTests(unittest.TestCase):
    def test_nested_and_reordered_factors(self):
        x = Expr.symbol("x")
        minus = Expr.constant(-1)
        for inner in (Expr.multiply(minus, x), Expr.multiply(x, minus)):
            for double in (Expr.multiply(minus, inner), Expr.multiply(inner, minus)):
                source = Expr.add(Expr.constant(3), double)
                step = remove_double_negation(source, (1,))
                self.assertEqual(step.output_expr, Expr.add(Expr.constant(3), x))
                self.assertEqual(step.expression_path, (1,))
                self.assertEqual(step.rule_id, "arithmetic.remove_double_negation")
                self.assertIs(step.input_expr, source)

    def test_invalid_targets_and_paths(self):
        x = Expr.symbol("x")
        minus = Expr.constant(-1)
        for source in (
            x,
            Expr.multiply(minus, x),
            Expr.multiply(minus, Expr.multiply(minus, x, x)),
            Expr.add(minus, Expr.multiply(minus, x)),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                remove_double_negation(source)
        for path in ((-1,), (True,), (9,), [0]):
            with self.subTest(path=path), self.assertRaises(ValueError):
                remove_double_negation(x, path)
        with self.assertRaises(TypeError):
            remove_double_negation("x")


# {
#   責務: [MultiplicativeCollectionTests: 入れ子の積の局所集約を検証する],
#   フィールド: [],
# }
class MultiplicativeCollectionTests(unittest.TestCase):
    # {
    #   責務: [test_nested_collection: 共有枝と厳密な積を確認する],
    #   処理: [1: 指定枝を集約する, 2: 他の枝と記録を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_nested_collection(self):
        x = Expr.symbol("x")
        shared = Expr.multiply(
            Expr.multiply(x, Expr.constant(Fraction(2, 3))),
            Expr.constant(Fraction(-3, 4)),
        )
        source = Expr.add(shared, shared)
        first = collect_multiplicative_constants(source, (0,))
        self.assertEqual(
            first.output_expr.args[0], Expr.multiply(x, Expr.constant(Fraction(-1, 2)))
        )
        self.assertIs(first.output_expr.args[1], shared)
        self.assertIs(first.input_expr, source)
        self.assertEqual(first.expression_path, (0,))
        self.assertEqual(first.rule_id, "arithmetic.collect_multiplicative_constants")
        self.assertEqual(first.verification, VerificationStatus.UNVERIFIED)
        second = collect_multiplicative_constants(first.output_expr, (1,))
        CalculationTrace((first, second))
        self.assertIs(source.args[0], shared)

    # {
    #   責務: [test_invalid_targets: 対象外の構造と位置を拒否する],
    #   処理: [1: 非定数と不正な位置を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_invalid_targets(self):
        x = Expr.symbol("x")
        c = Expr.constant(2)
        for source in (
            x,
            Expr.multiply(x, c),
            Expr.multiply(Expr.multiply(c, x), c),
            Expr.multiply(Expr.multiply(x, c), x),
            Expr.add(Expr.multiply(x, c), c),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                collect_multiplicative_constants(source)
        for path in ((-1,), (True,), (9,), [0], (0, 0)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                collect_multiplicative_constants(x, path)
        with self.assertRaises(TypeError):
            collect_multiplicative_constants("x")


# {
#   責務: [ReciprocalTests: 定数の逆数の厳密性と適用条件を検証する],
#   フィールド: [],
# }
class ReciprocalTests(unittest.TestCase):
    # {
    #   責務: [test_exact_reciprocal: 有理数の逆数と指定枝を確認する],
    #   処理: [1: 共有枝の片側を変形して記録を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_exact_reciprocal(self):
        from math_sim.learning.rules import fold_reciprocal

        shared = Expr.power(Expr.constant(Fraction(-2, 3)), Expr.constant(-1))
        source = Expr.add(shared, shared)
        step = fold_reciprocal(source, (0,))
        self.assertEqual(step.output_expr.args[0], Expr.constant(Fraction(-3, 2)))
        self.assertIs(step.output_expr.args[1], shared)
        self.assertEqual(step.rule_id, "arithmetic.fold_reciprocal")
        self.assertEqual(step.expression_path, (0,))
        self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)
        CalculationTrace((step, fold_reciprocal(step.output_expr, (1,))))

    # {
    #   責務: [test_invalid_reciprocal: ゼロと対象外の式を拒否する],
    #   処理: [1: 不正な底と指数と位置を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_invalid_reciprocal(self):
        from math_sim.learning.rules import fold_reciprocal

        c = Expr.constant
        x = Expr.symbol("x")
        for source in (
            x,
            Expr.power(c(0), c(-1)),
            Expr.power(x, c(-1)),
            Expr.power(c(2), x),
            Expr.power(c(2), c(1)),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                fold_reciprocal(source)
        for path in ((-1,), (True,), (9,), [0], (0, 0)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                fold_reciprocal(x, path)
        with self.assertRaises(TypeError):
            fold_reciprocal("x")


# {
#   責務: [ReciprocalSignTests: 逆数の負号移動と適用条件を検査する],
#   フィールド: [],
# }
class ReciprocalSignTests(unittest.TestCase):
    # {
    #   責務: [test_sign_positions: 両方の因子位置とトレースを確認する],
    #   処理: [1: 指定枝を変形して他枝を比較する],
    #   引数: [], 戻り値: [],
    # }
    def test_sign_positions(self):
        from math_sim.learning.rules import extract_reciprocal_sign

        x, minus = Expr.symbol("x"), Expr.constant(-1)
        for product in (Expr.multiply(minus, x), Expr.multiply(x, minus)):
            reciprocal = Expr.power(product, minus)
            source = Expr.add(reciprocal, reciprocal)
            step = extract_reciprocal_sign(source, (0,))
            self.assertEqual(
                step.output_expr.args[0], Expr.multiply(minus, Expr.power(x, minus))
            )
            self.assertIs(step.output_expr.args[1], reciprocal)
            self.assertEqual(step.expression_path, (0,))
            self.assertEqual(step.rule_id, "arithmetic.extract_reciprocal_sign")
            self.assertEqual(step.conditions, ("逆数の対象因子が非ゼロ",))
            self.assertEqual(step.verification, VerificationStatus.CONDITIONAL)
            CalculationTrace((step, extract_reciprocal_sign(step.output_expr, (1,))))

    # {
    #   責務: [test_reject_invalid: 対象外の式と位置を拒否する],
    #   処理: [1: 指数と因子と位置の制約を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_reject_invalid(self):
        from math_sim.learning.rules import extract_reciprocal_sign

        x, c = Expr.symbol("x"), Expr.constant
        for source in (
            x,
            Expr.power(Expr.multiply(c(-1), x), c(2)),
            Expr.power(Expr.multiply(c(-1), x, x), c(-1)),
            Expr.power(Expr.multiply(c(2), x), c(-1)),
            Expr.power(Expr.multiply(c(-1), c(0)), c(-1)),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                extract_reciprocal_sign(source)
        for path in ((-1,), (True,), (9,), [0], (0,)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                extract_reciprocal_sign(x, path)
        with self.assertRaises(TypeError):
            extract_reciprocal_sign("x")


# {
#   責務: [DoubleReciprocalTests: 二重逆数の適用と拒否を検査する],
#   フィールド: [],
# }
class DoubleReciprocalTests(unittest.TestCase):
    # {
    #   責務: [test_local_step: 指定枝と条件と連続性を確認する],
    #   処理: [1: 二重逆数を除去して他枝と記録を比較する],
    #   引数: [], 戻り値: [],
    # }
    def test_local_step(self):
        from math_sim.learning.rules import remove_double_reciprocal

        x, minus = Expr.symbol("x"), Expr.constant(-1)
        reciprocal = Expr.power(x, minus)
        double = Expr.power(reciprocal, minus)
        source = Expr.add(double, double)
        step = remove_double_reciprocal(source, (0,))
        self.assertEqual(step.output_expr.args[0], x)
        self.assertIs(step.output_expr.args[1], double)
        self.assertEqual(step.expression_path, (0,))
        self.assertEqual(step.rule_id, "arithmetic.remove_double_reciprocal")
        self.assertEqual(step.conditions, ("逆数の対象因子が非ゼロ",))
        self.assertEqual(step.verification, VerificationStatus.CONDITIONAL)
        final = remove_double_reciprocal(step.output_expr, (1,))
        CalculationTrace((step, final))
        self.assertEqual(final.output_expr, Expr.add(x, x))
        root = Expr.power(Expr.power(Expr.constant(Fraction(2, 3)), minus), minus)
        self.assertEqual(
            remove_double_reciprocal(root).output_expr, Expr.constant(Fraction(2, 3))
        )
        deep = Expr.multiply(Expr.add(double, x), x)
        nested = remove_double_reciprocal(deep, (0, 0))
        self.assertEqual(nested.output_expr, Expr.multiply(Expr.add(x, x), x))
        self.assertIs(nested.output_expr.args[1], x)

    # {
    #   責務: [test_reject_invalid: ゼロと対象外の入力を拒否する],
    #   処理: [1: 指数と位置の制約を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_reject_invalid(self):
        from math_sim.learning.rules import remove_double_reciprocal

        x, c = Expr.symbol("x"), Expr.constant
        for source in (
            x,
            Expr.power(x, c(-1)),
            Expr.power(Expr.power(x, c(2)), c(-1)),
            Expr.power(Expr.power(x, c(-1)), c(2)),
            Expr.power(Expr.power(c(0), c(-1)), c(-1)),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                remove_double_reciprocal(source)
        for path in ((-1,), (True,), (9,), [0], (0,)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                remove_double_reciprocal(x, path)
        with self.assertRaises(TypeError):
            remove_double_reciprocal("x")


# {
#   責務: [SubtractedZeroTests: 明示的なゼロ減算の簡約を検査する],
#   フィールド: [],
# }
class SubtractedZeroTests(unittest.TestCase):
    # {
    #   責務: [test_local_step: 積の順序と指定枝の保持を確認する],
    #   処理: [1: 両方の積順で変形と記録を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_local_step(self):
        from math_sim.learning.rules import remove_subtracted_zero

        x, c = Expr.symbol("x"), Expr.constant
        for a, b in ((c(-1), c(0)), (c(0), c(-1))):
            term = Expr.add(x, Expr.multiply(a, b))
            source = Expr.multiply(term, term)
            step = remove_subtracted_zero(source, (0,))
            self.assertEqual(step.output_expr, Expr.multiply(x, term))
            self.assertIs(step.output_expr.args[1], term)
            self.assertEqual(step.expression_path, (0,))
            self.assertEqual(step.rule_id, "arithmetic.remove_subtracted_zero")
            self.assertEqual(step.conditions, ())
            self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)

    # {
    #   責務: [test_reject_invalid: 対象外の式と位置を拒否する],
    #   処理: [1: 非ゼロと不正な構造を検査する],
    #   引数: [], 戻り値: [],
    # }
    def test_reject_invalid(self):
        from math_sim.learning.rules import remove_subtracted_zero

        x, c = Expr.symbol("x"), Expr.constant
        for source in (
            x,
            Expr.add(x, c(0)),
            Expr.add(x, Expr.multiply(c(-1), c(1))),
            Expr.add(x, Expr.multiply(x, c(0))),
            Expr.add(x, Expr.multiply(c(-1), c(0), c(1))),
            Expr.add(Expr.multiply(c(-1), c(0)), x),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                remove_subtracted_zero(source)
        for path in ((-1,), (True,), (9,), [0], (0,)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                remove_subtracted_zero(x, path)
        with self.assertRaises(TypeError):
            remove_subtracted_zero("x")


# {
#   責務: [AddedZeroTests: 明示的なゼロ加算の簡約を検査する],
#   フィールド: [],
# }
class AddedZeroTests(unittest.TestCase):
    # {
    #   責務: [test_local_step: 両側のゼロと指定枝の保持を確認する],
    #   処理: [1: 左右のゼロを変形して記録を比較する],
    #   引数: [], 戻り値: [],
    # }
    def test_local_step(self):
        from math_sim.learning.rules import remove_added_zero

        x, c = Expr.symbol("x"), Expr.constant
        for term in (Expr.add(x, c(0)), Expr.add(c(0), x)):
            source = Expr.multiply(term, term)
            step = remove_added_zero(source, (0,))
            self.assertEqual(step.output_expr, Expr.multiply(x, term))
            self.assertIs(step.output_expr.args[1], term)
            self.assertEqual(step.expression_path, (0,))
            self.assertEqual(step.rule_id, "arithmetic.remove_added_zero")
            self.assertEqual(step.conditions, ())
            self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)
        self.assertEqual(remove_added_zero(Expr.add(c(0), c(0))).output_expr, c(0))

    # {
    #   責務: [test_reject_invalid: 対象外の構造と位置を拒否する],
    #   処理: [1: 不正な入力を検査する],
    #   引数: [], 戻り値: [],
    # }
    def test_reject_invalid(self):
        from math_sim.learning.rules import remove_added_zero

        x, c = Expr.symbol("x"), Expr.constant
        for source in (
            x,
            Expr.add(x, c(1)),
            Expr.add(x, x, c(0)),
            Expr.multiply(x, c(0)),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                remove_added_zero(source)
        for path in ((-1,), (True,), (9,), [0], (0,)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                remove_added_zero(x, path)
        with self.assertRaises(TypeError):
            remove_added_zero("x")


# {
#   責務: [PowerOneTests: 指数1の累乗の簡約を検査する],
#   フィールド: [],
# }
class PowerOneTests(unittest.TestCase):
    # {
    #   責務: [test_local_step: 底と指定枝の保持を確認する],
    #   処理: [1: ゼロと負数と記号の底を検査する],
    #   引数: [], 戻り値: [],
    # }
    def test_local_step(self):
        from math_sim.learning.rules import remove_power_one

        x, c = Expr.symbol("x"), Expr.constant
        for base in (x, c(0), c(-2), Expr.add(x, c(3))):
            term = Expr.power(base, c(1))
            source = Expr.multiply(term, term)
            step = remove_power_one(source, (0,))
            self.assertEqual(step.output_expr, Expr.multiply(base, term))
            self.assertIs(step.output_expr.args[1], term)
            self.assertEqual(step.expression_path, (0,))
            self.assertEqual(step.rule_id, "arithmetic.remove_power_one")
            self.assertEqual(step.conditions, ())
            self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)
        self.assertEqual(remove_power_one(Expr.power(x, c(1))).output_expr, x)

    # {
    #   責務: [test_reject_invalid: 指数と位置の不一致を拒否する],
    #   処理: [1: 対象外の式と位置を検査する],
    #   引数: [], 戻り値: [],
    # }
    def test_reject_invalid(self):
        from fractions import Fraction

        from math_sim.learning.rules import remove_power_one

        x, c = Expr.symbol("x"), Expr.constant
        for source in (
            x,
            Expr.power(x, c(0)),
            Expr.power(x, c(-1)),
            Expr.power(x, c(Fraction(1, 2))),
            Expr.power(x, x),
            Expr.power(x, Expr.add(c(0), c(1))),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                remove_power_one(source)
        for path in ((-1,), (True,), (9,), [0], (0,)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                remove_power_one(x, path)
        with self.assertRaises(TypeError):
            remove_power_one("x")


# {
#   責務: [PowerZeroTests: 指数0の条件付き簡約を検査する],
#   フィールド: [],
# }
class PowerZeroTests(unittest.TestCase):
    # {
    #   責務: [test_local_step: 条件と指定枝を保持する],
    #   処理: [1: 指定位置だけを置換する], 引数: [], 戻り値: [],
    # }
    def test_local_step(self):
        from math_sim.learning.rules import remove_power_zero

        x, c = Expr.symbol("x"), Expr.constant
        power = Expr.power(x, c(0))
        source = Expr.add(power, power)
        step = remove_power_zero(source, (0,))
        self.assertEqual(step.output_expr, Expr.add(c(1), power))
        self.assertIs(step.output_expr.args[1], power)
        self.assertIs(step.input_expr, source)
        self.assertEqual(step.expression_path, (0,))
        self.assertEqual(step.rule_id, "arithmetic.remove_power_zero")
        self.assertEqual(step.verification, VerificationStatus.CONDITIONAL)
        self.assertTrue(step.conditions)
        self.assertEqual(remove_power_zero(Expr.power(c(2), c(0))).output_expr, c(1))

    # {
    #   責務: [test_reject_invalid: ゼロ底と対象外の式を拒否する],
    #   処理: [1: 式と位置の制約を検査する], 引数: [], 戻り値: [],
    # }
    def test_reject_invalid(self):
        from math_sim.learning.rules import remove_power_zero

        x, c = Expr.symbol("x"), Expr.constant
        for source in (
            Expr.power(c(0), c(0)),
            Expr.power(x, c(1)),
            Expr.power(x, x),
            x,
            Expr.add(x, c(0)),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                remove_power_zero(source)
        for path in ((-1,), (True,), (2,), [0], (0, 0)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                remove_power_zero(Expr.power(x, c(0)), path)
        with self.assertRaises(TypeError):
            remove_power_zero("x")


# {
#   責務: [SubtractedSelfTests: 同一式の減算を検査する],
#   フィールド: [],
# }
class SubtractedSelfTests(unittest.TestCase):
    # {
    #   責務: [test_local_step: 条件と指定枝を保持する],
    #   処理: [1: 負の係数の両順序を検査する], 引数: [], 戻り値: [],
    # }
    def test_local_step(self):
        from math_sim.learning.rules import remove_subtracted_self

        x, c = Expr.symbol("x"), Expr.constant
        for negative in (Expr.multiply(c(-1), x), Expr.multiply(x, c(-1))):
            target = Expr.add(Expr.symbol("x"), negative)
            source = Expr.multiply(target, x)
            step = remove_subtracted_self(source, (0,))
            self.assertEqual(step.output_expr, Expr.multiply(c(0), x))
            self.assertIs(step.output_expr.args[1], x)
            self.assertEqual(step.expression_path, (0,))
            self.assertEqual(step.rule_id, "arithmetic.remove_subtracted_self")
            self.assertEqual(step.verification, VerificationStatus.CONDITIONAL)
            self.assertTrue(step.conditions)

    # {
    #   責務: [test_reject_invalid: 異なる式と不正な位置を拒否する],
    #   処理: [1: 対象構造と位置を検査する], 引数: [], 戻り値: [],
    # }
    def test_reject_invalid(self):
        from math_sim.learning.rules import remove_subtracted_self

        x, y, c = Expr.symbol("x"), Expr.symbol("y"), Expr.constant
        for source in (
            x,
            Expr.add(x, y),
            Expr.add(x, Expr.multiply(c(-1), y)),
            Expr.add(x, Expr.multiply(c(2), x)),
            Expr.add(x, x, Expr.multiply(c(-1), x)),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                remove_subtracted_self(source)
        for path in ((-1,), (True,), (2,), [0], (0, 0)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                remove_subtracted_self(Expr.add(x, x), path)
        with self.assertRaises(TypeError):
            remove_subtracted_self("x")


# {
#   責務: [MultipliedZeroTests: ゼロとの積の条件付き簡約を検査する],
#   フィールド: [],
# }
class MultipliedZeroTests(unittest.TestCase):
    # {
    #   責務: [test_local_step: 定義域の条件と指定枝を保持する],
    #   処理: [1: ゼロ因子の両順序と未定義になり得る因子を検査する],
    #   引数: [], 戻り値: [],
    # }
    def test_local_step(self):
        from math_sim.learning.rules import remove_multiplied_zero

        x, c = Expr.symbol("x"), Expr.constant
        factor = Expr.power(x, c(-1))
        for target in (Expr.multiply(c(0), factor), Expr.multiply(factor, c(0))):
            with self.subTest(target=target):
                source = Expr.add(target, factor)
                step = remove_multiplied_zero(source, (0,))
                self.assertEqual(step.output_expr, Expr.add(c(0), factor))
                self.assertIs(step.output_expr.args[1], factor)
                self.assertIs(step.input_expr, source)
                self.assertEqual(step.expression_path, (0,))
                self.assertEqual(step.rule_id, "arithmetic.remove_multiplied_zero")
                self.assertEqual(step.verification, VerificationStatus.CONDITIONAL)
                self.assertTrue(step.conditions)

    # {
    #   責務: [test_reject_invalid: 対象外の積と位置を拒否する],
    #   処理: [1: 構造と引数の制約を検査する], 引数: [], 戻り値: [],
    # }
    def test_reject_invalid(self):
        from math_sim.learning.rules import remove_multiplied_zero

        x, c = Expr.symbol("x"), Expr.constant
        for source in (
            x,
            Expr.add(c(0), x),
            Expr.multiply(x, x),
            Expr.multiply(c(0), c(0)),
            Expr.multiply(c(0), x, x),
            Expr.multiply(c(1), x),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                remove_multiplied_zero(source)
        for path in ((-1,), (True,), (2,), [0], (0, 0)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                remove_multiplied_zero(Expr.multiply(c(0), x), path)
        with self.assertRaises(TypeError):
            remove_multiplied_zero("x")


# {
#   責務: [ReciprocalProductTests: 因子と逆数の条件付き簡約を検査する],
#   フィールド: [],
# }
class ReciprocalProductTests(unittest.TestCase):
    # {
    #   責務: [test_local_step: 両順序と指定位置を検査する],
    #   処理: [1: 素因子が累乗の場合も構造を保持する], 引数: [], 戻り値: [],
    # }
    def test_local_step(self):
        from math_sim.learning.rules import cancel_reciprocal_product

        x, c = Expr.symbol("x"), Expr.constant
        for factor in (x, Expr.power(x, c(2))):
            reciprocal = Expr.power(factor, c(-1))
            for target in (
                Expr.multiply(factor, reciprocal),
                Expr.multiply(reciprocal, factor),
            ):
                source = Expr.add(target, x)
                step = cancel_reciprocal_product(source, (0,))
                self.assertEqual(step.output_expr, Expr.add(c(1), x))
                self.assertIs(step.output_expr.args[1], x)
                self.assertIs(step.input_expr, source)
                self.assertEqual(step.expression_path, (0,))
                self.assertEqual(step.rule_id, "arithmetic.cancel_reciprocal_product")
                self.assertEqual(step.verification, VerificationStatus.CONDITIONAL)
                self.assertTrue(step.conditions)

    # {
    #   責務: [test_reject_invalid: 不正な積と位置を拒否する],
    #   処理: [1: 零底と異なる因子を検査する], 引数: [], 戻り値: [],
    # }
    def test_reject_invalid(self):
        from math_sim.learning.rules import cancel_reciprocal_product

        x, y, c = Expr.symbol("x"), Expr.symbol("y"), Expr.constant
        for source in (
            x,
            Expr.add(x, Expr.power(x, c(-1))),
            Expr.multiply(c(0), Expr.power(c(0), c(-1))),
            Expr.multiply(x, Expr.power(y, c(-1))),
            Expr.multiply(x, Expr.power(x, c(1))),
            Expr.multiply(x, Expr.power(x, c(-1)), x),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                cancel_reciprocal_product(source)
        for path in ((-1,), (True,), (2,), [0], (0, 0)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                cancel_reciprocal_product(Expr.multiply(x, Expr.power(x, c(-1))), path)
        with self.assertRaises(TypeError):
            cancel_reciprocal_product("x")


# {
#   責務: [DistributionTests: 和を含む積の分配を検査する],
#   フィールド: [],
# }
class DistributionTests(unittest.TestCase):
    # {
    #   責務: [test_local_step: 両順序の分配と指定枝の保持を確認する],
    #   処理: [1: 和が左右にある積を分配する, 2: 係数と項の順序を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_local_step(self):
        from math_sim.learning.rules import distribute_multiplication

        x, y, c = Expr.symbol("x"), Expr.symbol("y"), Expr.constant
        for source, expected in (
            (
                Expr.multiply(Expr.add(x, y), c(2)),
                Expr.add(Expr.multiply(x, c(2)), Expr.multiply(y, c(2))),
            ),
            (
                Expr.multiply(c(2), Expr.add(x, y)),
                Expr.add(Expr.multiply(c(2), x), Expr.multiply(c(2), y)),
            ),
        ):
            with self.subTest(source=source):
                step = distribute_multiplication(source)
                self.assertEqual(step.rule_id, "arithmetic.distribute_multiplication")
                self.assertEqual(step.output_expr, expected)
                self.assertEqual(step.conditions, ())
                self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)
        nested = Expr.multiply(Expr.power(x, c(2)), Expr.add(x, c(1)))
        wrapped = Expr.add(nested, y)
        step = distribute_multiplication(wrapped, (0,))
        self.assertEqual(step.expression_path, (0,))
        self.assertEqual(
            step.output_expr,
            Expr.add(
                Expr.add(
                    Expr.multiply(Expr.power(x, c(2)), x),
                    Expr.multiply(Expr.power(x, c(2)), c(1)),
                ),
                y,
            ),
        )

    # {
    #   責務: [test_nary_sum: 三項以上の和も順序を保って分配する],
    #   処理: [1: 三項和との積を分配する, 2: 項の個数と順序を確認する],
    #   引数: [], 戻り値: [],
    # }
    def test_nary_sum(self):
        from math_sim.learning.rules import distribute_multiplication

        x, y, c = Expr.symbol("x"), Expr.symbol("y"), Expr.constant
        step = distribute_multiplication(Expr.multiply(Expr.add(x, y, c(2)), c(3)))
        self.assertEqual(
            step.output_expr,
            Expr.add(
                Expr.multiply(x, c(3)),
                Expr.multiply(y, c(3)),
                Expr.multiply(c(2), c(3)),
            ),
        )
        self.assertEqual(len(step.output_expr.args), 3)

    # {
    #   責務: [test_reject_invalid: 和を持たない積と不正な位置を拒否する],
    #   処理: [1: 対象構造と位置の誤りを確認する], 引数: [], 戻り値: [],
    # }
    def test_reject_invalid(self):
        from math_sim.learning.rules import distribute_multiplication

        x, y, c = Expr.symbol("x"), Expr.symbol("y"), Expr.constant
        for source in (
            x,
            Expr.add(x, y),
            Expr.multiply(x, y),
            Expr.power(Expr.add(x, y), c(2)),
            Expr.multiply(Expr.add(x, y), Expr.add(x, c(1))),
            Expr.multiply(Expr.add(x, y), Expr.add(y, c(1)), x),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                distribute_multiplication(source)
        for path in ((-1,), (True,), (2,), [0], (0, 0)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                distribute_multiplication(Expr.multiply(Expr.add(x, y), c(2)), path)
        with self.assertRaises(TypeError):
            distribute_multiplication("x")


# {
#   責務: [LikeTermsTests: 同類項まとめの変形と拒否条件を検査する],
#   フィールド: [],
# }
class LikeTermsTests(unittest.TestCase):
    # {
    #   責務: [test_local_step: 同類項の係数を足し、他の項を保つ],
    #   処理: [1: 係数付きの同類項と裸の項をまとめる, 2: 定数項と異なる項を保つ],
    #   引数: [], 戻り値: [],
    # }
    def test_local_step(self):
        from math_sim.learning.rules import combine_like_terms

        x, y, c = Expr.symbol("x"), Expr.symbol("y"), Expr.constant
        source = Expr.add(Expr.multiply(c(2), x), c(4), Expr.multiply(x, c(3)), y)
        step = combine_like_terms(source)
        self.assertEqual(step.rule_id, "arithmetic.combine_like_terms")
        self.assertEqual(
            step.output_expr,
            Expr.add(Expr.multiply(c(5), x), c(4), y),
        )
        self.assertEqual(step.conditions, ())
        self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)
        bare = combine_like_terms(Expr.add(x, Expr.multiply(x, c(2)), y))
        self.assertEqual(bare.output_expr, Expr.add(Expr.multiply(c(3), x), y))
        cancelled = combine_like_terms(
            Expr.add(Expr.multiply(c(2), x), Expr.multiply(c(-2), x), y)
        )
        self.assertEqual(cancelled.output_expr, Expr.add(c(0), y))
        # 相殺で式が消えるため、定義条件を残して条件付きとする
        self.assertEqual(cancelled.conditions, ("相殺した式が定義されている",))
        self.assertEqual(cancelled.verification, VerificationStatus.CONDITIONAL)
        single = combine_like_terms(Expr.add(x, x))
        self.assertEqual(single.output_expr, Expr.multiply(c(2), x))
        mixed = combine_like_terms(
            Expr.add(
                Expr.multiply(x, c(2)), Expr.multiply(x, c(3)), Expr.multiply(c(4), x)
            )
        )
        self.assertEqual(mixed.output_expr, Expr.multiply(x, c(9)))
        nested = Expr.multiply(
            Expr.add(Expr.multiply(c(2), x), Expr.multiply(c(3), x)), y
        )
        inner = combine_like_terms(nested, (0,))
        self.assertEqual(inner.expression_path, (0,))
        self.assertEqual(inner.output_expr, Expr.multiply(Expr.multiply(c(5), x), y))

    # {
    #   責務: [test_reject_invalid: 同類項のない和と不正な対象を拒否する],
    #   処理: [1: 対象構造と位置の誤りを確認する], 引数: [], 戻り値: [],
    # }
    def test_reject_invalid(self):
        from math_sim.learning.rules import combine_like_terms

        x, y, c = Expr.symbol("x"), Expr.symbol("y"), Expr.constant
        for source in (
            x,
            Expr.multiply(c(2), x),
            Expr.add(x, y),
            Expr.add(x, c(2), c(3)),
            Expr.add(Expr.multiply(c(2), x), Expr.multiply(c(2), y)),
            Expr.power(Expr.add(x, x), c(2)),
            # 三因子以上の積は項全体を構造で比較するため、まとめない
            Expr.add(Expr.multiply(c(2), x, y), Expr.multiply(c(3), x, y)),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                combine_like_terms(source)
        for path in ((-1,), (True,), (1,), [0], (0, 0)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                combine_like_terms(Expr.add(x, x), path)
        with self.assertRaises(TypeError):
            combine_like_terms("x")


# {
#   責務: [FactorCommonTests: 共通の定数因数をくくり出す変形と拒否条件を検査する],
#   フィールド: [],
# }
class FactorCommonTests(unittest.TestCase):
    # {
    #   責務: [test_local_step: 最大公約数の因数をくくり出し、残りの項を保つ],
    #   処理: [1: 整数係数と分数係数をくくる, 2: 負の先頭係数と入れ子の和を扱う],
    #   引数: [], 戻り値: [],
    # }
    def test_local_step(self):
        from math_sim.learning.rules import factor_common_constant

        x, y, c = Expr.symbol("x"), Expr.symbol("y"), Expr.constant
        step = factor_common_constant(Expr.add(Expr.multiply(c(4), x), c(6)))
        self.assertEqual(step.rule_id, "arithmetic.factor_common_constant")
        self.assertEqual(
            step.output_expr,
            Expr.multiply(c(2), Expr.add(Expr.multiply(c(2), x), c(3))),
        )
        self.assertEqual(step.conditions, ())
        self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)
        fractions = factor_common_constant(
            Expr.add(
                Expr.multiply(c(Fraction(1, 2)), x),
                Expr.multiply(c(Fraction(1, 3)), y),
            )
        )
        self.assertEqual(
            fractions.output_expr,
            Expr.multiply(
                c(Fraction(1, 6)),
                Expr.add(Expr.multiply(c(3), x), Expr.multiply(c(2), y)),
            ),
        )
        negative = factor_common_constant(Expr.add(Expr.multiply(c(-2), x), c(-4)))
        self.assertEqual(
            negative.output_expr,
            Expr.multiply(c(-2), Expr.add(x, c(2))),
        )
        nested = factor_common_constant(
            Expr.add(Expr.add(Expr.multiply(c(2), x), Expr.multiply(c(4), y)), c(6))
        )
        self.assertEqual(
            nested.output_expr,
            Expr.multiply(c(2), Expr.add(x, Expr.multiply(c(2), y), c(3))),
        )
        inside = factor_common_constant(
            Expr.multiply(Expr.add(Expr.multiply(c(4), x), c(6)), y), (0,)
        )
        self.assertEqual(inside.expression_path, (0,))
        self.assertEqual(
            inside.output_expr,
            Expr.multiply(
                Expr.multiply(c(2), Expr.add(Expr.multiply(c(2), x), c(3))),
                y,
            ),
        )
        wrapped = factor_common_constant(
            Expr.multiply(c(3), Expr.add(Expr.multiply(c(4), x), c(6))), (1,)
        )
        self.assertEqual(
            wrapped.output_expr,
            Expr.multiply(
                c(3), Expr.multiply(c(2), Expr.add(Expr.multiply(c(2), x), c(3)))
            ),
        )
        deep = factor_common_constant(
            Expr.add(
                Expr.add(
                    Expr.add(Expr.multiply(c(2), x), c(4)), Expr.multiply(c(6), y)
                ),
                c(8),
            )
        )
        self.assertEqual(
            deep.output_expr,
            Expr.multiply(c(2), Expr.add(x, c(2), Expr.multiply(c(3), y), c(4))),
        )

    # {
    #   責務: [test_reject_invalid: 共通因数のない和と不正な対象を拒否する],
    #   処理: [1: 対象構造と位置の誤りを確認する], 引数: [], 戻り値: [],
    # }
    def test_reject_invalid(self):
        from math_sim.learning.rules import factor_common_constant

        x, y, c = Expr.symbol("x"), Expr.symbol("y"), Expr.constant
        for source in (
            x,
            Expr.multiply(c(2), x),
            Expr.add(Expr.multiply(c(2), x), Expr.multiply(c(3), y)),
            Expr.add(Expr.multiply(c(2), x), c(3)),
            Expr.add(c(0), c(0)),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                factor_common_constant(source)
        for path in ((-1,), (True,), (1,), [0], (0, 0)):
            with self.subTest(path=path), self.assertRaises(ValueError):
                factor_common_constant(Expr.add(Expr.multiply(c(4), x), c(6)), path)
        # 位置は妥当だが対象が和でない場合も拒否する
        with self.assertRaises(ValueError):
            factor_common_constant(
                Expr.multiply(Expr.add(Expr.multiply(c(4), x), c(6)), y), (1,)
            )
        with self.assertRaises(TypeError):
            factor_common_constant("x")
