"""Local dataset path authorization."""

from dataclasses import dataclass, field
from pathlib import Path


# {
#   責務: [DatasetScope: データセットの許可範囲を保持する],
#   フィールド: [root: 許可ディレクトリ, writable: 書込許可]
# }
@dataclass(frozen=True)
class DatasetScope:
    """Explicitly granted dataset root and write permission."""

    root: Path
    writable: bool = False
    root_identity: tuple[int, int] = field(init=False, repr=False)

    # {
    #   責務: [__post_init__: 許可ディレクトリを検証する],
    #   処理: [1: 実在するパスを解決する, 2: ディレクトリを確認して保存する],
    #   引数: [なし],
    #   戻り値: [なし]
    # }
    def __post_init__(self) -> None:
        root = self.root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("Dataset root must be a directory")
        identity = root.stat()
        object.__setattr__(self, "root_identity", (identity.st_dev, identity.st_ino))
        object.__setattr__(self, "root", root)

    # {
    #   責務: [authorize: パスと書込権限を検証する],
    #   処理: [1: 書込権限を確認する, 2: パスを解決する, 3: 許可範囲を確認する],
    #   引数: [path: 対象パス, write: 書込要求],
    #   戻り値: [許可された絶対パス]
    # }
    def authorize(self, path: Path, *, write: bool = False) -> Path:
        """Resolve a path within the granted root before use."""
        if write and not self.writable:
            raise PermissionError("Dataset scope is read-only")
        candidate = (self.root / path).resolve()
        if not candidate.is_relative_to(self.root):
            raise PermissionError("Path is outside the dataset scope")
        return candidate
