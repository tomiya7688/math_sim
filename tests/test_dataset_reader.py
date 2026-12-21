import os
import tempfile
import unittest
from pathlib import Path

from math_sim.data_access.reader import open_dataset_read
from math_sim.data_access.scope import DatasetScope


@unittest.skipUnless(
    os.open in os.supports_dir_fd
    and hasattr(os, "O_NOFOLLOW")
    and hasattr(os, "O_DIRECTORY"),
    "Directory-relative no-follow access unavailable",
)
class DatasetReaderTests(unittest.TestCase):
    def test_reads_regular_file_without_write_access(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.csv").write_bytes(b"value\n42\n")
            with open_dataset_read(DatasetScope(root), Path("sample.csv")) as stream:
                self.assertEqual(stream.read(), b"value\n42\n")
                self.assertFalse(stream.writable())

    def test_rejects_outside_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            root = parent / "data"
            root.mkdir()
            outside = parent / "outside.csv"
            outside.write_bytes(b"outside")
            for path in (outside, Path("../outside.csv")):
                with self.subTest(path=path), self.assertRaises(PermissionError):
                    open_dataset_read(DatasetScope(root), path)

    def test_rejects_symlink_escape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            root = parent / "data"
            root.mkdir()
            outside = parent / "outside.csv"
            outside.write_bytes(b"outside")
            (root / "link.csv").symlink_to(outside)
            (root / "linkdir").symlink_to(parent, target_is_directory=True)
            for path in (Path("link.csv"), Path("linkdir/outside.csv")):
                with self.subTest(path=path), self.assertRaises(OSError):
                    open_dataset_read(DatasetScope(root), path)

    def test_rejects_replaced_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            root = parent / "data"
            root.mkdir()
            scope = DatasetScope(root)
            root.rename(parent / "old")
            root.mkdir()
            (root / "sample.csv").write_bytes(b"sample")
            with self.assertRaises(PermissionError):
                open_dataset_read(scope, Path("sample.csv"))


class UnsupportedReaderTests(unittest.TestCase):
    @unittest.skipIf(
        os.open in os.supports_dir_fd
        and hasattr(os, "O_NOFOLLOW")
        and hasattr(os, "O_DIRECTORY"),
        "Directory-relative access available",
    )
    def test_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(PermissionError):
                open_dataset_read(DatasetScope(Path(directory)), Path("sample.csv"))
