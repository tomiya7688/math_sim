"""Regression tests for disclosure warnings in the export confirmation flow."""

import unittest
from unittest.mock import patch

from math_sim.data_access.export import ExportMetadata, authorize_external_export
from math_sim.ui.export_confirmation import confirm_external_export


class ExportPrivacyFlowTests(unittest.TestCase):
    def test_cancel_keeps_export_unauthorized(self):
        metadata = ExportMetadata(True, False, 2)
        with patch(
            "math_sim.ui.export_confirmation.messagebox.askyesno", return_value=False
        ) as ask:
            confirmed = confirm_external_export(None, metadata)
        self.assertFalse(confirmed)
        self.assertIn("Export contains sensitive data", ask.call_args.args[1])
        self.assertIn("Small groups may identify individuals", ask.call_args.args[1])
        with self.assertRaises(PermissionError):
            authorize_external_export(metadata, user_confirmed=confirmed)

    def test_anonymized_export_still_requires_consent(self):
        metadata = ExportMetadata(True, True, 5)
        with self.assertRaises(PermissionError):
            authorize_external_export(metadata)
        with patch(
            "math_sim.ui.export_confirmation.messagebox.askyesno", return_value=True
        ) as ask:
            confirmed = confirm_external_export(None, metadata)
        self.assertNotIn("Small groups may identify", ask.call_args.args[1])
        self.assertEqual(
            authorize_external_export(metadata, user_confirmed=confirmed), ()
        )
