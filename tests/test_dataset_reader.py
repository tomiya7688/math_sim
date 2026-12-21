import os
import tempfile
import unittest
from pathlib import Path

from math_sim.data_access.reader import DatasetReader
from math_sim.data_access.scope import DatasetScope


SUPPORTED = (
    os.open in os.supports_dir_fd
    and hasattr(os, "O_NOFOLLOW")
    and hasattr(os, "O_DIRECTORY")
)


@unittest.skipUnless(SUPPORTED, "Directory-relative no-follow access unavailable")
class DatasetReaderTests(unittest.TestCase):
    def test_reads_regular_file_without_write_access(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.csv").write_bytes(b"value\n42\n")
            with DatasetReader(DatasetScope(root)) as reader:
                with reader.open(Path("sample.csv")) as stream:
                    self.assertEqual(stream.read(), b"value\n42\n")
                    self.assertFalse(stream.writable())
            with self.assertRaises(RuntimeError):
                reader.open(Path("sample.csv"))

    def test_rejects_outside_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            root = parent / "data"
            root.mkdir()
            outside = parent / "outside.csv"
            outside.write_bytes(b"outside")
            with DatasetReader(DatasetScope(root)) as reader:
                for path in (outside, Path("../outside.csv")):
                    with self.subTest(path=path), self.assertRaises(PermissionError):
                        reader.open(path)

    def test_rejects_symlink_escape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            root = parent / "data"
            root.mkdir()
            outside = parent / "outside.csv"
            outside.write_bytes(b"outside")
            (root / "link.csv").symlink_to(outside)
            (root / "linkdir").symlink_to(parent, target_is_directory=True)
            with DatasetReader(DatasetScope(root)) as reader:
                for path in (Path("link.csv"), Path("linkdir/outside.csv")):
                    with self.subTest(path=path), self.assertRaises(OSError):
                        reader.open(path)

    def test_grant_does_not_follow_replaced_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            root = parent / "data"
            root.mkdir()
            (root / "sample.csv").write_bytes(b"original")
            with DatasetReader(DatasetScope(root)) as reader:
                root.rename(parent / "old")
                root.mkdir()
                (root / "sample.csv").write_bytes(b"replacement")
                with reader.open(Path("sample.csv")) as stream:
                    self.assertEqual(stream.read(), b"original")


class UnsupportedReaderTests(unittest.TestCase):
    @unittest.skipIf(SUPPORTED, "Directory-relative access available")
    def test_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(PermissionError):
                with DatasetReader(DatasetScope(Path(directory))):
                    self.fail("Unsupported access")
