"""Exercise the real Tk summary widgets when a display is available."""

import os
import tkinter as tk
import unittest

from math_sim.ui.describe_page import DescribePage


class DescribeWidgetTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            if os.environ.get("CI", "").lower() == "true":
                raise
            self.skipTest(f"Tk display unavailable: {exc}")
        self.addCleanup(self.root.destroy)
        self.page = DescribePage(self.root)
        self.page.pack(fill="both", expand=True)
        self.root.update()

    def test_summary_updates_after_input_and_resize(self):
        self.page.data.delete("1.0", "end")
        self.page.data.insert("1.0", '{"score": [2, 4, 6, null]}')
        self.page.research.set(True)
        self.page.run()
        self.root.update()
        self.assertIn("mean: 4", self.page.output.cget("text"))
        self.assertIn("variance_method", self.page.output.cget("text"))
        self.assertEqual(len(self.page.graph.find_all()), 4)
        coords_before = [self.page.graph.coords(i) for i in self.page.graph.find_all()]
        self.root.geometry("800x400")
        self.root.update()
        self.assertEqual(len(self.page.graph.find_all()), 4)
        coords_after = [self.page.graph.coords(i) for i in self.page.graph.find_all()]
        self.assertNotEqual(coords_before, coords_after)

    def test_invalid_input_clears_existing_graph(self):
        self.page.data.delete("1.0", "end")
        self.page.data.insert("1.0", '{"score": [2, 4, 6]}')
        self.page.run()
        before = self.page.output.cget("text")
        self.assertTrue(before)
        self.page.data.delete("1.0", "end")
        self.page.data.insert("1.0", "invalid")
        self.page.run()
        self.root.update()
        self.assertEqual(self.page.graph.find_all(), ())
        after = self.page.output.cget("text")
        self.assertNotEqual(after, before)
        self.assertIn("Expecting value", after)
