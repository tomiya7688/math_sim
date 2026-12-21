"""Tests for summary presentation."""

import unittest

from math_sim.statistics.metadata import describe_dataset_column
from math_sim.summary_presentation import present_summary


class PresentationTests(unittest.TestCase):
    def test_research_metadata_and_chart_points(self):
        view = present_summary(
            describe_dataset_column("data", "x", [1, 3, None], sample=True)
        )
        self.assertEqual(view.points, (("mean", 2), ("median", 2)))
        self.assertEqual(dict(view.details)["variance_method"], "sample")
        self.assertEqual(dict(view.details)["missing_count"], "1")

    def test_empty_has_no_chart_points(self):
        view = present_summary(describe_dataset_column("data", "x", [None]))
        self.assertEqual(view.points, ())
        self.assertEqual(view.column, "x")
