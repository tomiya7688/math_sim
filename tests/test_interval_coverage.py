"""Seeded normal-population coverage checks for paired and Welch intervals."""

import random
import unittest

from math_sim.statistics.independent_interval import independent_confidence_interval
from math_sim.statistics.paired_interval import paired_confidence_interval


class IntervalCoverageTests(unittest.TestCase):
    def test_paired_normal_difference_coverage(self):
        rng = random.Random(27001)
        trials = 400
        covered = 0
        for _ in range(trials):
            before = [rng.gauss(3.0, 2.0) for _ in range(12)]
            after = [value + rng.gauss(1.5, 1.0) for value in before]
            interval = paired_confidence_interval(before, after)
            covered += interval.lower <= 1.5 <= interval.upper
        # At 95% coverage the binomial standard error is about 0.011.
        self.assertGreaterEqual(covered / trials, 0.91)
        self.assertLessEqual(covered / trials, 0.99)

    def test_welch_unequal_normal_populations_coverage(self):
        rng = random.Random(27002)
        trials = 400
        covered = 0
        for _ in range(trials):
            first = [rng.gauss(3.0, 2.0) for _ in range(16)]
            second = [rng.gauss(1.0, 1.0) for _ in range(20)]
            interval = independent_confidence_interval(first, second)
            covered += interval.lower <= 2.0 <= interval.upper
        # Welch coverage is approximate; allow roughly four standard errors.
        self.assertGreaterEqual(covered / trials, 0.91)
        self.assertLessEqual(covered / trials, 0.99)
