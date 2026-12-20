from pathlib import Path

import pytest

from math_sim.data_access.scope import DatasetScope


def test_scope_restricts_paths_and_writes(tmp_path: Path) -> None:
    root = tmp_path / "data"
    root.mkdir()
    scope = DatasetScope(root)
    assert scope.authorize(Path("sample.csv")) == root / "sample.csv"
    with pytest.raises(PermissionError):
        scope.authorize(Path("../outside.csv"))
    with pytest.raises(PermissionError):
        scope.authorize(Path("sample.csv"), write=True)
    assert (
        DatasetScope(root, writable=True).authorize(Path("out.csv"), write=True)
        == root / "out.csv"
    )


def test_scope_rejects_symlink_escape(tmp_path: Path) -> None:
    root = tmp_path / "data"
    root.mkdir()
    try:
        (root / "escape").symlink_to(tmp_path, target_is_directory=True)
    except OSError:
        pytest.skip("Symlink creation unavailable")
    with pytest.raises(PermissionError):
        DatasetScope(root).authorize(Path("escape/out.csv"))
