"""Tests for the dataset describe command."""

import unittest
from unittest.mock import Mock

from math_sim.application.data_describe import DataDescribeCommand


class DescribeCommandTests(unittest.TestCase):
    def test_selected_columns_and_provenance(self):
        loader = Mock(return_value={"height": iter([1, None, 3]), "age": [2, 4]})
        result = DataDescribeCommand(loader).execute("experiment", ["height"])
        loader.assert_called_once_with("experiment")
        self.assertEqual(list(result), ["height"])
        self.assertEqual(result["height"].summary.mean, 2)
        self.assertEqual(result["height"].metadata.dataset_id, "experiment")
        self.assertEqual(result["height"].metadata.missing_count, 1)

    def test_unsupported_options_do_not_load(self):
        loader = Mock()
        command = DataDescribeCommand(loader)
        for options in ({"groupby": "class"}, {"missing_policy": "error"}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                command.execute("experiment", ["height"], **options)
        loader.assert_not_called()

    def test_unknown_column(self):
        command = DataDescribeCommand(lambda _: {"height": [1]})
        with self.assertRaises(KeyError):
            command.execute("experiment", ["unknown"])

    def test_invalid_numeric_data(self):
        command = DataDescribeCommand(lambda _: {"height": ["invalid"]})
        with self.assertRaises(TypeError):
            command.execute("experiment", ["height"])
