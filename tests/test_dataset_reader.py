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
# {
#   責務: [DatasetReaderTests: 対応環境の読み取り許可境界を検証する],
#   フィールド: []
# }
class DatasetReaderTests(unittest.TestCase):
    # {
    #   責務: [test_reads_regular_file_without_write_access: 通常ファイルを読み取り専用で開く],
    #   処理: [1: 一時ディレクトリで条件を再現し結果を検証する],
    #   引数: [],
    #   戻り値: []
    # }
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

    # {
    #   責務: [test_rejects_outside_file: 許可範囲外のパスを拒否する],
    #   処理: [1: 一時ディレクトリで条件を再現し結果を検証する],
    #   引数: [],
    #   戻り値: []
    # }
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

    # {
    #   責務: [test_rejects_symlink_escape: リンクによる範囲外アクセスを拒否する],
    #   処理: [1: 一時ディレクトリで条件を再現し結果を検証する],
    #   引数: [],
    #   戻り値: []
    # }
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

    # {
    #   責務: [test_search_only_directory: 一覧権限のないディレクトリを通過する],
    #   処理: [1: 検索専用ディレクトリで読み取りを確認する],
    #   引数: [],
    #   戻り値: []
    # }
    @unittest.skipUnless(hasattr(os, "O_PATH"), "O_PATH unavailable")
    def test_search_only_directory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "data"
            root.mkdir()
            (root / "sample.csv").write_bytes(b"sample")
            root.chmod(0o111)
            try:
                if os.access(root, os.R_OK):
                    self.skipTest("Directory read permission cannot be restricted")
                with DatasetReader(DatasetScope(root)) as reader:
                    with reader.open(Path("sample.csv")) as stream:
                        self.assertEqual(stream.read(), b"sample")
            finally:
                root.chmod(0o700)

    # {
    #   責務: [test_rejects_replaced_ancestor: 祖先のリンク差し替えを拒否する],
    #   処理: [1: 一時ディレクトリで条件を再現し結果を検証する],
    #   引数: [],
    #   戻り値: []
    # }
    def test_rejects_replaced_ancestor(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            container = parent / "container"
            root = container / "data"
            root.mkdir(parents=True)
            scope = DatasetScope(root)
            container.rename(parent / "original")
            outside = parent / "outside"
            (outside / "data").mkdir(parents=True)
            container.symlink_to(outside, target_is_directory=True)
            with self.assertRaises(OSError):
                with DatasetReader(scope):
                    self.fail("Replaced ancestor was followed")

    # {
    #   責務: [test_grant_does_not_follow_replaced_root: 保持中の許可が置換先へ移らないことを確認する],
    #   処理: [1: 一時ディレクトリで条件を再現し結果を検証する],
    #   引数: [],
    #   戻り値: []
    # }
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


# {
#   責務: [UnsupportedReaderTests: 非対応環境での拒否を検証する],
#   フィールド: []
# }
class UnsupportedReaderTests(unittest.TestCase):
    @unittest.skipIf(SUPPORTED, "Directory-relative access available")
    # {
    #   責務: [test_fails_closed: 非対応環境で読み取りを拒否する],
    #   処理: [1: 一時ディレクトリで条件を再現し結果を検証する],
    #   引数: [],
    #   戻り値: []
    # }
    def test_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(PermissionError):
                with DatasetReader(DatasetScope(Path(directory))):
                    self.fail("Unsupported access")
