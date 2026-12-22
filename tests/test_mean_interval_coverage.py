"""Seeded coverage check for the Student t mean interval."""

import random
import unittest

from math_sim.statistics.mean_interval import mean_confidence_interval


class MeanIntervalCoverageTests(unittest.TestCase):
    def test_normal_population_coverage(self):
        rng = random.Random(270)
        covered = 0
        trials = 500
        for _ in range(trials):
            sample = [rng.gauss(2.0, 1.5) for _ in range(12)]
            interval = mean_confidence_interval(sample)
            covered += interval.lower <= 2.0 <= interval.upper
        # A broad tolerance accounts for Monte Carlo sampling variation.
        self.assertGreaterEqual(covered / trials, 0.94)
        self.assertLessEqual(covered / trials, 0.99)
