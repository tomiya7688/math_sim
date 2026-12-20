"""Tests for explicit export confirmation."""

import unittest
from unittest.mock import patch

from math_sim.data_access.export import ExportMetadata
from math_sim.ui.export_confirmation import confirm_external_export


class ExportConfirmationTests(unittest.TestCase):
    @patch("math_sim.ui.export_confirmation.messagebox.askyesno", return_value=False)
    def test_cancel_is_respected(self, ask):
        self.assertFalse(confirm_external_export(None, ExportMetadata(True, False, 2)))
        self.assertEqual(ask.call_args.kwargs["default"], "no")
        self.assertIn("Small groups", ask.call_args.args[1])

    @patch("math_sim.ui.export_confirmation.messagebox.askyesno", return_value=True)
    def test_confirmation_is_returned(self, ask):
        self.assertTrue(confirm_external_export(None, ExportMetadata(False, True)))
