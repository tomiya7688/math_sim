"""Exercise the summary view controller without a display."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from math_sim.ui.describe_page import DescribePage


class DescribePageTests(unittest.TestCase):
    def test_research_details_and_graph(self):
        page = SimpleNamespace(
            data=Mock(),
            dataset_id=Mock(),
            column=Mock(),
            research=Mock(),
            graph=Mock(),
            output=Mock(),
        )
        page.data.get.return_value = '{"score": [10, 20, 30, null]}'
        page.dataset_id.get.return_value = "lesson"
        page.column.get.return_value = "score"
        page.research.get.return_value = True
        page.graph.winfo_width.return_value = 500
        DescribePage.run(page)
        text = page.output.configure.call_args.kwargs["text"]
        self.assertIn("mean: 20", text)
        self.assertIn("variance_method", text)
        self.assertEqual(page.graph.create_rectangle.call_count, 2)

    def test_invalid_input_clears_graph(self):
        page = SimpleNamespace(data=Mock(), graph=Mock(), output=Mock())
        page.data.get.return_value = "invalid"
        DescribePage.run(page)
        page.graph.delete.assert_called_once_with("all")
        page.output.configure.assert_called_once()
        page.graph.create_rectangle.assert_not_called()

    def test_deep_json_reports_error(self):
        page = SimpleNamespace(data=Mock(), graph=Mock(), output=Mock())
        page.data.get.return_value = "[" * 2000 + "]" * 2000
        DescribePage.run(page)
        page.output.configure.assert_called_once()
        page.graph.create_rectangle.assert_not_called()
