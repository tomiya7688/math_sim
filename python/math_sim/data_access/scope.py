"""Local dataset path authorization."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DatasetScope:
    """Explicitly granted dataset root and write permission."""

    root: Path
    writable: bool = False

    def __post_init__(self) -> None:
        root = self.root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("Dataset root must be a directory")
        object.__setattr__(self, "root", root)

    def authorize(self, path: Path, *, write: bool = False) -> Path:
        """Resolve a path within the granted root before use."""
        if write and not self.writable:
            raise PermissionError("Dataset scope is read-only")
        candidate = (self.root / path).resolve()
        if not candidate.is_relative_to(self.root):
            raise PermissionError("Path is outside the dataset scope")
        return candidate
