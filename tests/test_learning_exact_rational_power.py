"""Tests for folding exact rational roots with bounded exponents."""

import unittest
from fractions import Fraction

from math_sim.learning.expression import Expr
from math_sim.learning.rules import fold_exact_rational_power
from math_sim.learning.trace import VerificationStatus


class ExactRationalPowerTests(unittest.TestCase):
    def test_exact_results(self):
        for base, exponent, expected in (
            (4, Fraction(1, 2), 2),
            (Fraction(9, 16), Fraction(-3, 2), Fraction(64, 27)),
            (-8, Fraction(2, 3), 4),
            (-8, Fraction(-1, 3), Fraction(-1, 2)),
            (0, Fraction(2, 3), 0),
            (1, Fraction(63, 64), 1),
        ):
            with self.subTest(base=base, exponent=exponent):
                source = Expr.power(Expr.constant(base), Expr.constant(exponent))
                step = fold_exact_rational_power(source)
                self.assertIs(step.input_expr, source)
                self.assertEqual(step.output_expr, Expr.constant(expected))
                self.assertEqual(step.expression_path, ())
                self.assertEqual(step.verification, VerificationStatus.UNVERIFIED)

    def test_nested_target_preserves_other_branches(self):
        sibling = Expr.symbol("x")
        source = Expr.add(
            sibling,
            Expr.multiply(
                Expr.constant(5),
                Expr.power(Expr.constant(27), Expr.constant(Fraction(2, 3))),
            ),
        )
        step = fold_exact_rational_power(source, (1, 1))
        self.assertIs(step.input_expr, source)
        self.assertEqual(step.expression_path, (1, 1))
        self.assertEqual(
            step.output_expr,
            Expr.add(sibling, Expr.multiply(Expr.constant(5), Expr.constant(9))),
        )
        self.assertIs(step.output_expr.args[0], sibling)

    def test_denominator_64_boundary(self):
        exponent = Expr.constant(Fraction(1, 64))
        source = Expr.power(Expr.constant(2**64), exponent)
        self.assertEqual(
            fold_exact_rational_power(source).output_expr, Expr.constant(2)
        )
        source = Expr.power(Expr.constant(2 ** (4096 * 64)), exponent)
        with self.assertRaises(ValueError):
            fold_exact_rational_power(source)

    def test_result_size_boundary(self):
        source = Expr.power(Expr.constant(2**8190), Expr.constant(Fraction(1, 2)))
        self.assertEqual(
            fold_exact_rational_power(source).output_expr, Expr.constant(2**4095)
        )
        source = Expr.power(Expr.constant(2**4096), Expr.constant(Fraction(3, 2)))
        with self.assertRaises(ValueError):
            fold_exact_rational_power(source)

    def test_rejects_unsupported_powers(self):
        for base, exponent in (
            (2, Fraction(1, 2)),
            (-4, Fraction(1, 2)),
            (0, Fraction(-1, 3)),
            (4, 2),
            (4, Fraction(65, 2)),
            (4, Fraction(-65, 2)),
            (4, Fraction(1, 65)),
            (2**8192, Fraction(1, 2)),
            (Fraction(1, 2**8192), Fraction(1, 2)),
        ):
            with (
                self.subTest(
                    base_bits=Fraction(base).numerator.bit_length(), exponent=exponent
                ),
                self.assertRaises(ValueError),
            ):
                fold_exact_rational_power(
                    Expr.power(Expr.constant(base), Expr.constant(exponent))
                )
        for source in (
            Expr.constant(4),
            Expr.power(Expr.symbol("x"), Expr.constant(Fraction(1, 2))),
            Expr.power(Expr.constant(4), Expr.symbol("n")),
            Expr.power(
                Expr.add(Expr.constant(2), Expr.constant(2)),
                Expr.constant(Fraction(1, 2)),
            ),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                fold_exact_rational_power(source)

    def test_rejects_invalid_paths_and_input(self):
        source = Expr.power(Expr.constant(4), Expr.constant(Fraction(1, 2)))
        for path in ((-1,), (True,), (2,), (0,), [0]):
            with self.subTest(path=path), self.assertRaises(ValueError):
                fold_exact_rational_power(source, path)
        with self.assertRaises(TypeError):
            fold_exact_rational_power("4")
