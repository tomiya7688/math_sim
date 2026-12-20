import unittest

from math_sim.data_access.export import ExportMetadata, authorize_external_export


class ExportAuthorizationTests(unittest.TestCase):
    def test_requires_confirmation_even_when_anonymized(self) -> None:
        with self.assertRaises(PermissionError):
            authorize_external_export(ExportMetadata(False, True))

    def test_warns_about_sensitive_and_small_groups(self) -> None:
        warnings = authorize_external_export(
            ExportMetadata(True, False, 2), user_confirmed=True
        )
        self.assertEqual(
            warnings,
            ("Export contains sensitive data", "Small groups may identify individuals"),
        )

    def test_rejects_invalid_group_size(self) -> None:
        with self.assertRaises(ValueError):
            ExportMetadata(False, True, 0)
