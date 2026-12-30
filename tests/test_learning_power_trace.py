"""Integration of real calculation steps."""

import unittest

from math_sim.learning.expression import Expr
from math_sim.learning.rules import remove_added_zero, remove_one_base_power
from math_sim.learning.trace import CalculationTrace, VerificationStatus


class PowerTraceTests(unittest.TestCase):
    def test_conditional_then_unverified(self):
        power = Expr.power(Expr.constant(1), Expr.symbol("x"))
        source = Expr.add(power, Expr.constant(0))
        first = remove_one_base_power(source, (0,))
        second = remove_added_zero(first.output_expr)
        trace = CalculationTrace((first, second))
        self.assertEqual(trace.steps[-1].output_expr, Expr.constant(1))
        self.assertEqual(first.verification, VerificationStatus.CONDITIONAL)
        self.assertTrue(first.conditions)
        self.assertEqual(second.verification, VerificationStatus.UNVERIFIED)
        with self.assertRaises(ValueError):
            CalculationTrace((second, first))
