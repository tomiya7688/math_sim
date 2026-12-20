import tempfile
import unittest
from pathlib import Path

from math_sim.data_access.export import ExportMetadata
from math_sim.data_access.result_writer import write_shared_result
from math_sim.data_access.scope import DatasetScope


class ResultWriterTests(unittest.TestCase):
    def test_requires_consent_and_write_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            metadata = ExportMetadata(True, False, 2)
            with self.assertRaises(PermissionError):
                write_shared_result(
                    DatasetScope(root, True), Path("out.csv"), "data", metadata
                )
            with self.assertRaises(PermissionError):
                write_shared_result(
                    DatasetScope(root),
                    Path("out.csv"),
                    "data",
                    metadata,
                    user_confirmed=True,
                )
            with self.assertRaises(PermissionError):
                write_shared_result(
                    DatasetScope(root, True),
                    Path("../outside.csv"),
                    "data",
                    metadata,
                    user_confirmed=True,
                )
            self.assertFalse((root / "out.csv").exists())

    def test_writes_once_and_returns_warnings(self):
        with tempfile.TemporaryDirectory() as directory:
            scope = DatasetScope(Path(directory), True)
            metadata = ExportMetadata(True, False, 2)
            warnings = write_shared_result(
                scope, Path("out.csv"), "値", metadata, user_confirmed=True
            )
            self.assertEqual(len(warnings), 2)
            self.assertEqual((scope.root / "out.csv").read_text(encoding="utf-8"), "値")
            with self.assertRaises(FileExistsError):
                write_shared_result(
                    scope, Path("out.csv"), "changed", metadata, user_confirmed=True
                )
            self.assertEqual((scope.root / "out.csv").read_text(encoding="utf-8"), "値")
