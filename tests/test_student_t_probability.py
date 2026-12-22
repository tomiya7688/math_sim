"""Independent Student t probability reference tests."""

import math
import unittest

from math_sim.statistics.student_t_probability import student_t_p_value


class StudentTProbabilityTests(unittest.TestCase):
    def test_scipy_reference_values(self):
        # scipy.stats.t.sf(2, df) * 2
        for df, expected in [
            (1, 0.2951672353008665),
            (2, 0.18350341907227397),
            (10, 0.07338803477074037),
            (30, 0.054625044962983094),
        ]:
            with self.subTest(df=df):
                self.assertAlmostEqual(student_t_p_value(2, df), expected, places=13)

    def test_alternatives_and_symmetry(self):
        two = student_t_p_value(2, 10)
        self.assertAlmostEqual(student_t_p_value(2, 10, alternative="greater"), two / 2)
        self.assertAlmostEqual(student_t_p_value(-2, 10, alternative="less"), two / 2)
        self.assertAlmostEqual(
            student_t_p_value(2, 10, alternative="less"), 1 - two / 2
        )
        self.assertAlmostEqual(student_t_p_value(-2, 10), two)
        self.assertEqual(student_t_p_value(0, 10), 1)
        self.assertEqual(student_t_p_value(0, 10, alternative="greater"), 0.5)

    def test_invalid(self):
        for statistic, df in [
            (math.inf, 1),
            (math.nan, 1),
            (1, 0),
            (1, -1),
            (1, math.inf),
            (1, math.nan),
        ]:
            with (
                self.subTest(statistic=statistic, df=df),
                self.assertRaises(ValueError),
            ):
                student_t_p_value(statistic, df)
        for statistic, df in [(True, 1), (1, False), ("2", 1), (1, None)]:
            with self.subTest(statistic=statistic, df=df), self.assertRaises(TypeError):
                student_t_p_value(statistic, df)
        with self.assertRaises(ValueError):
            student_t_p_value(1, 2, alternative="invalid")

    def test_large_degrees_of_freedom(self):
        # 2 * scipy.stats.t.sf(2, df)
        for df, expected in [(1e9, 0.045500264166313246), (1e15, 0.04550026389635871)]:
            with self.subTest(df=df):
                self.assertAlmostEqual(student_t_p_value(2, df), expected, places=14)

    def test_large_df_switch_and_tails(self):
        # 2 * scipy.stats.t.sf(t, df)
        cases = [
            (99999999, 10, 1.524009463025164e-23),
            (100000000, 10, 1.524009463024796e-23),
            (100000000, 20, 5.5094625766577704e-89),
            (100000000, 35, 2.2582913677590818e-268),
        ]
        for df, statistic, expected in cases:
            with self.subTest(df=df, statistic=statistic):
                self.assertTrue(
                    math.isclose(
                        student_t_p_value(statistic, df), expected, rel_tol=2e-7
                    )
                )
        self.assertEqual(student_t_p_value(40, 100000000), 0.0)

    def test_smallest_positive_degrees_of_freedom(self):
        df = math.ulp(0.0)
        for statistic in [1.0, -1.0, float.fromhex("0x1.fffffffffffffp+1023")]:
            self.assertEqual(student_t_p_value(statistic, df), 1.0)
            self.assertEqual(student_t_p_value(statistic, df, alternative="less"), 0.5)
