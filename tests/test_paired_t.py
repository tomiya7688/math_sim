"""Reference and boundary tests for paired t statistics."""

import math
import unittest

from math_sim.statistics.paired_t import paired_t


class PairedTests(unittest.TestCase):
    def test_reference(self):
        result = paired_t([10, 20, 30, None], [11, 22, 33, 4])
        self.assertEqual((result.valid_count, result.missing_count), (3, 1))
        self.assertEqual(result.degrees_of_freedom, 2)
        self.assertAlmostEqual(result.statistic, 2 * math.sqrt(3))

    def test_direction(self):
        a = paired_t([1, 2, 3], [2, 4, 6])
        b = paired_t([2, 4, 6], [1, 2, 3])
        self.assertEqual(a.statistic, -b.statistic)

    def test_invalid(self):
        for a, b in [([1], []), ([1], [2]), ([1, 2], [2, 3]), ([None, 1], [2, 3])]:
            with self.assertRaises(ValueError):
                paired_t(a, b)
        with self.assertRaises(ValueError):
            paired_t([None, 1], [float("inf"), 3])
