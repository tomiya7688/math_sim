"""Read-only dataset access through directory-relative file descriptors."""

import os
import stat
from pathlib import Path
from typing import BinaryIO

from .scope import DatasetScope


# {
#   責務: [open_dataset_read: 許可ルートから通常ファイルを読み取り専用で開く],
#   処理: [1: ルート記述子を検証する, 2: リンクを拒否して相対取得する, 3: 通常ファイルを返す],
#   引数: [scope: 許可範囲, path: 対象パス],
#   戻り値: [ストリーム]
# }
def open_dataset_read(scope: DatasetScope, path: Path) -> BinaryIO:
    """Open an existing regular file without following symbolic links."""
    if (
        os.open not in os.supports_dir_fd
        or not hasattr(os, "O_NOFOLLOW")
        or not hasattr(os, "O_DIRECTORY")
    ):
        raise PermissionError("Protected dataset access is unsupported")
    if path.is_absolute():
        try:
            path = path.relative_to(scope.root)
        except ValueError as exc:
            raise PermissionError("Path is outside the dataset scope") from exc
    if not path.parts or ".." in path.parts:
        raise PermissionError("Invalid dataset path")

    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open(scope.root, directory_flags)
    try:
        identity = os.fstat(directory)
        if (
            not identity.st_ino
            or (identity.st_dev, identity.st_ino) != scope.root_identity
        ):
            raise PermissionError("Dataset root identity changed")
        for part in path.parts[:-1]:
            child = os.open(part, directory_flags, dir_fd=directory)
            os.close(directory)
            directory = child
        flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0)
        fd = os.open(path.parts[-1], flags, dir_fd=directory)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise PermissionError("Dataset access requires a regular file")
            stream = os.fdopen(fd, "rb")
        except BaseException:
            os.close(fd)
            raise
        return stream
    finally:
        os.close(directory)
