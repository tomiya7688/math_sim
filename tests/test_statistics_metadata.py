"""Tests for summary provenance."""

import unittest

from math_sim.statistics.metadata import describe_dataset_column


class MetadataTests(unittest.TestCase):
    def test_provenance(self):
        result = describe_dataset_column(
            "experiment", "height", iter([1, None, 3]), sample=True
        )
        self.assertEqual(result.summary.mean, 2)
        self.assertEqual(result.metadata.dataset_id, "experiment")
        self.assertEqual(result.metadata.column, "height")
        self.assertEqual(result.metadata.variance_method, "sample")
        self.assertEqual(
            (result.metadata.valid_count, result.metadata.missing_count), (2, 1)
        )

    def test_invalid_identity(self):
        with self.assertRaises(ValueError):
            describe_dataset_column(" ", "height", [])

    def test_invalid_types(self):
        for args, options in [
            ((None, "height", []), {}),
            (("data", 1, []), {}),
            (("data", "height", []), {"sample": "false"}),
        ]:
            with self.assertRaises(TypeError):
                describe_dataset_column(*args, **options)
