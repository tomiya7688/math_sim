"""Golden tests for numeric descriptive statistics."""

import math
import statistics
import unittest

from math_sim.statistics.descriptive import describe_numeric, quantile


# {
#   責務: [DescriptiveStatisticsTests: 数値要約の計算と入力検証を確認する],
#   フィールド: []
# }
class DescriptiveStatisticsTests(unittest.TestCase):
    # {
    #   責務: [test_golden: 手計算と標準ライブラリの結果を照合する],
    #   処理: [1: 欠損を含む入力を要約する, 2: 各指標を照合する],
    #   引数: [],
    #   戻り値: []
    # }
    def test_golden(self) -> None:
        values = [1, 2, 2, 3, 4]
        result = describe_numeric(iter([*values, None, math.nan]))
        self.assertEqual(
            (result.count, result.valid_count, result.missing_count), (7, 5, 2)
        )
        self.assertEqual(result.unique_count, 4)
        self.assertEqual(result.modes, (2,))
        self.assertEqual((result.minimum, result.maximum, result.total), (1, 4, 12))
        self.assertAlmostEqual(result.mean, statistics.mean(values))
        self.assertAlmostEqual(result.median, statistics.median(values))
        self.assertAlmostEqual(result.variance, statistics.pvariance(values))
        self.assertAlmostEqual(result.stddev, statistics.pstdev(values))
        self.assertEqual((result.q1, result.q3, result.iqr, result.mad), (2, 3, 1, 1))
        sample = describe_numeric(values, sample=True)
        self.assertAlmostEqual(sample.variance, statistics.variance(values))
        self.assertAlmostEqual(sample.stddev, statistics.stdev(values))

    # {
    #   責務: [test_quantiles: 線形補間と端点を確認する],
    #   処理: [1: 分位点を計算する, 2: 既知値と照合する],
    #   引数: [],
    #   戻り値: []
    # }
    def test_quantiles(self) -> None:
        values = [0, 10, 20, 30]
        for p, expected in ((0, 0), (0.25, 7.5), (0.5, 15), (1, 30)):
            with self.subTest(p=p):
                self.assertEqual(quantile(values, p), expected)
        self.assertIsNone(quantile([], 0.5))

    # {
    #   責務: [test_degenerate: 空入力と定数列を確認する],
    #   処理: [1: 境界値を要約する, 2: 未定義値と一致を確認する],
    #   引数: [],
    #   戻り値: []
    # }
    def test_degenerate(self) -> None:
        empty = describe_numeric([None, math.nan])
        self.assertEqual(
            (empty.valid_count, empty.missing_count, empty.total), (0, 2, 0)
        )
        self.assertEqual(empty.modes, ())
        for value in (
            empty.mean,
            empty.median,
            empty.variance,
            empty.stddev,
            empty.q1,
            empty.q3,
            empty.iqr,
            empty.mad,
        ):
            self.assertIsNone(value)
        one = describe_numeric([7], sample=True)
        self.assertIsNone(one.variance)
        self.assertIsNone(one.stddev)
        constant = describe_numeric([7, 7, 7])
        self.assertEqual(
            (constant.variance, constant.stddev, constant.iqr, constant.mad),
            (0, 0, 0, 0),
        )

    # {
    #   責務: [test_invalid: 不正な入力を拒否する],
    #   処理: [1: 型と無限大を検証する, 2: 分位点の範囲を検証する],
    #   引数: [],
    #   戻り値: []
    # }
    def test_invalid(self) -> None:
        for value in (True, "1", object()):
            with self.subTest(value=value), self.assertRaises(TypeError):
                describe_numeric([value])
        for value in (math.inf, -math.inf):
            with self.subTest(value=value), self.assertRaises(ValueError):
                describe_numeric([value])
        for p in (-0.1, 1.1, math.nan, math.inf):
            with self.subTest(p=p), self.assertRaises(ValueError):
                quantile([1, 2], p)

    # {
    #   責務: [test_precision: 大きな基準値と小さな差の分散を確認する],
    #   処理: [1: 精度が必要な入力を要約する, 2: 独立実装と照合する],
    #   引数: [],
    #   戻り値: []
    # }
    def test_precision(self) -> None:
        values = [1e12 + x for x in (0, 1, 2, 3, 1000)]
        result = describe_numeric(values)
        self.assertAlmostEqual(result.variance, statistics.pvariance(values))
        self.assertAlmostEqual(result.stddev, statistics.pstdev(values))
        self.assertEqual(describe_numeric([2, 1, 2, 1]).modes, (1, 2))

    # {
    #   責務: [test_tiny_deviation: 分散が丸めでゼロになる場合の標準偏差を確認する],
    #   処理: [1: 微小な入力を要約する, 2: 標準ライブラリと比較する],
    #   引数: [],
    #   戻り値: []
    # }
    def test_tiny_deviation(self) -> None:
        values = [0.0, 1e-200]
        result = describe_numeric(values)
        self.assertEqual(result.stddev, statistics.pstdev(values))
        self.assertGreater(result.stddev, 0)
