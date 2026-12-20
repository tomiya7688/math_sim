import unittest
from unittest.mock import patch

from math_sim.data_access.export import ExportMetadata
from math_sim.ui.export_confirmation import save_confirmed_result


class ExportConfirmationTests(unittest.TestCase):
    @patch(
        "math_sim.ui.export_confirmation.confirm_external_export", return_value=False
    )
    @patch("math_sim.data_access.result_writer.write_shared_result")
    def test_cancel_does_not_write(self, writer, confirm):
        self.assertIsNone(
            save_confirmed_result(None, None, None, "", ExportMetadata(False, True))
        )
        writer.assert_not_called()

    @patch("math_sim.ui.export_confirmation.confirm_external_export", return_value=True)
    @patch("math_sim.data_access.result_writer.write_shared_result", return_value=())
    def test_confirmation_reaches_writer(self, writer, confirm):
        metadata = ExportMetadata(True, False)
        self.assertEqual(
            save_confirmed_result(None, "scope", "path", "text", metadata), ()
        )
        writer.assert_called_once_with(
            "scope", "path", "text", metadata, user_confirmed=True
        )
