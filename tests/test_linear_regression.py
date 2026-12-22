"""Independent reference cases for simple linear regression."""

import math
import unittest

from math_sim.statistics.linear import linear_fit


# {
#   責務: [LinearFitTests: 単回帰の既知値と境界を確認する],
#   フィールド: []
# }
class LinearFitTests(unittest.TestCase):
    # {
    #   責務: [test_reference: 手計算した回帰係数を照合する],
    #   処理: [1: ノイズのあるデータを回帰する, 2: 係数と決定係数を照合する],
    #   引数: [],
    #   戻り値: []
    # }
    def test_reference(self) -> None:
        # x mean 2, y mean 7/3, Sxx 2, Sxy 2, Syy 8/3.
        result = linear_fit([(1, 1), (2, 3), (3, 3), (None, 4), (4, math.nan)])
        self.assertEqual((result.count, result.missing_count), (3, 2))
        self.assertEqual(result.slope, 1)
        self.assertAlmostEqual(result.intercept, 1 / 3)
        self.assertAlmostEqual(result.r_squared, 3 / 4)

    # {
    #   責務: [test_boundaries: 定数と不足データを確認する],
    #   処理: [1: 退化入力を計算する, 2: 未定義値を確認する],
    #   引数: [],
    #   戻り値: []
    # }
    def test_boundaries(self) -> None:
        self.assertIsNone(linear_fit([]).slope)
        self.assertIsNone(linear_fit([(1, 2), (1, 3)]).slope)
        result = linear_fit([(1, 5), (2, 5)])
        self.assertEqual(
            (result.slope, result.intercept, result.r_squared), (0, 5, None)
        )
        with self.assertRaises(ValueError):
            linear_fit([(math.inf, None)])
        with self.assertRaises(ValueError):
            linear_fit([(0, 0), (1e-308, 1e308)])
        with self.assertRaises(TypeError):
            linear_fit([(True, 1)])
