import tempfile
import unittest
from pathlib import Path

from math_sim.data_access.scope import DatasetScope


class DatasetScopeTests(unittest.TestCase):
    def test_scope_restricts_paths_and_writes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "data"
            root.mkdir()
            scope = DatasetScope(root)
            self.assertEqual(scope.authorize(Path("sample.csv")), root / "sample.csv")
            with self.assertRaises(PermissionError):
                scope.authorize(Path("../outside.csv"))
            with self.assertRaises(PermissionError):
                scope.authorize(Path("sample.csv"), write=True)
            self.assertEqual(
                DatasetScope(root, writable=True).authorize(
                    Path("out.csv"), write=True
                ),
                root / "out.csv",
            )

    def test_scope_rejects_symlink_escape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "data"
            root.mkdir()
            try:
                (root / "escape").symlink_to(Path(directory), target_is_directory=True)
            except OSError:
                self.skipTest("Symlink creation unavailable")
            with self.assertRaises(PermissionError):
                DatasetScope(root).authorize(Path("escape/out.csv"))
