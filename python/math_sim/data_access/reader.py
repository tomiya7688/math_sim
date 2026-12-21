"""Read-only dataset access through a retained directory descriptor."""

import os
import stat
from pathlib import Path
from typing import BinaryIO

from .scope import DatasetScope


# {
#   責務: [DatasetReader: 許可ルートの記述子を保持する],
#   フィールド: [scope: 許可範囲]
# }
class DatasetReader:
    """Acquire a read grant on entry and release it on exit.

    Use from one thread. The grant refers to the opened directory even if renamed.
    """

    # {
    #   責務: [__init__: 許可範囲を保持する],
    #   処理: [1: 許可範囲を保持する, 2: 未取得状態にする],
    #   引数: [scope: 許可範囲],
    #   戻り値: []
    # }
    def __init__(self, scope: DatasetScope) -> None:
        self.scope = scope
        self._directory: int | None = None

    # {
    #   責務: [__enter__: 許可ルートを開く],
    #   処理: [1: 対応機能を確認する, 2: ルートを開く],
    #   引数: [],
    #   戻り値: [読み取り許可]
    # }
    def __enter__(self) -> "DatasetReader":
        if self._directory is not None:
            raise RuntimeError("Reader already open")
        if (
            os.open not in os.supports_dir_fd
            or not hasattr(os, "O_NOFOLLOW")
            or not hasattr(os, "O_DIRECTORY")
        ):
            raise PermissionError("Protected dataset access is unsupported")
        flags = getattr(os, "O_PATH", os.O_RDONLY) | os.O_DIRECTORY | os.O_NOFOLLOW
        root = self.scope.root
        directory = os.open(root.anchor, flags)
        try:
            for part in root.parts[1:]:
                child = os.open(part, flags, dir_fd=directory)
                os.close(directory)
                directory = child
        except BaseException:
            os.close(directory)
            raise
        self._directory = directory
        return self

    # {
    #   責務: [__exit__: 許可ルートを閉じる],
    #   処理: [1: 記述子を閉じる, 2: 未取得状態にする],
    #   引数: [args: コンテキスト終了情報],
    #   戻り値: []
    # }
    def __exit__(self, *args: object) -> None:
        if self._directory is not None:
            os.close(self._directory)
            self._directory = None

    # {
    #   責務: [open: 許可ルートから通常ファイルを開く],
    #   処理: [1: パスを検証する, 2: 相対取得する, 3: 通常ファイルを返す],
    #   引数: [path: 対象パス],
    #   戻り値: [読み取りストリーム]
    # }
    def open(self, path: Path) -> BinaryIO:
        """Open a regular file without following symbolic links."""
        if self._directory is None:
            raise RuntimeError("Reader is closed")
        if path.is_absolute():
            try:
                path = path.relative_to(self.scope.root)
            except ValueError as exc:
                raise PermissionError("Path is outside the dataset scope") from exc
        if not path.parts or ".." in path.parts:
            raise PermissionError("Invalid dataset path")

        directory_flags = (
            getattr(os, "O_PATH", os.O_RDONLY) | os.O_DIRECTORY | os.O_NOFOLLOW
        )
        directory = os.dup(self._directory)
        try:
            for part in path.parts[:-1]:
                child = os.open(part, directory_flags, dir_fd=directory)
                os.close(directory)
                directory = child
            flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0)
            fd = os.open(path.parts[-1], flags, dir_fd=directory)
            try:
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    raise PermissionError("Dataset access requires a regular file")
                return os.fdopen(fd, "rb")
            except BaseException:
                os.close(fd)
                raise
        finally:
            os.close(directory)
