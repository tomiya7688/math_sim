from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from math_sim.user_functions.approval import ExecutionApproval, authorize_user_code
from math_sim.user_functions.catalog import FunctionCatalog
from math_sim.user_functions.contracts import FunctionSpec
from math_sim.user_functions.providers import create_provider
from math_sim.user_functions.storage import load_spec, save_spec
from math_sim.user_functions.worker import load_approved_python


def _approve(spec: FunctionSpec):
    return authorize_user_code(spec, confirm=lambda _spec, _report: True)


def test_arbitrary_code_requires_a_separate_explicit_approval(tmp_path: Path) -> None:
    source = tmp_path / "function.py"
    source.write_text(
        "def evaluate(values, context):\n    return values[0] + 1\n", encoding="utf-8"
    )
    spec = FunctionSpec(name="custom", provider="python", path=str(source))

    with pytest.raises(PermissionError, match="explicit user approval"):
        create_provider(spec)

    provider = create_provider(spec, approval=_approve(spec))
    assert provider.evaluate([4]).value == 5


def test_security_warning_override_does_not_authorize_execution(tmp_path: Path) -> None:
    source = tmp_path / "warning.py"
    source.write_text(
        "print('loaded')\ndef evaluate(values, context):\n    return 1\n",
        encoding="utf-8",
    )
    spec = FunctionSpec(
        name="warning",
        provider="python",
        path=str(source),
        allow_security_warnings=True,
    )
    stored = tmp_path / "warning.json"
    save_spec(spec, stored)
    untrusted_json_spec = load_spec(stored)

    with pytest.raises(PermissionError, match="explicit user approval"):
        create_provider(untrusted_json_spec)


def test_rejected_user_confirmation_does_not_issue_approval(tmp_path: Path) -> None:
    source = tmp_path / "function.py"
    source.write_text(
        "def evaluate(values, context):\n    return 1\n", encoding="utf-8"
    )
    spec = FunctionSpec(name="custom", provider="python", path=str(source))

    with pytest.raises(PermissionError, match="did not approve"):
        authorize_user_code(spec, confirm=lambda _spec, _report: False)


def test_approval_binds_provider_path_content_and_permissions(tmp_path: Path) -> None:
    source = tmp_path / "function.py"
    source.write_text(
        "def evaluate(values, context):\n    return 1\n", encoding="utf-8"
    )
    spec = FunctionSpec(name="custom", provider="python", path=str(source))
    approval = _approve(spec)

    assert approval.provider == "python"
    assert approval.path == str(source.resolve())
    assert approval.sha256 == hashlib.sha256(source.read_bytes()).hexdigest()
    assert approval.entrypoint == "evaluate"
    assert approval.permissions == frozenset({"execute_as_current_user"})

    with pytest.raises(TypeError, match="only be issued"):
        ExecutionApproval(
            "python",
            str(source.resolve()),
            approval.sha256,
            "evaluate",
            approval.permissions,
            _issuer=object(),
        )


def test_approval_binds_python_entrypoint(tmp_path: Path) -> None:
    source = tmp_path / "function.py"
    source.write_text(
        "def evaluate(values, context):\n    return 1\n"
        "def other(values, context):\n    return 2\n",
        encoding="utf-8",
    )
    spec = FunctionSpec(name="custom", provider="python", path=str(source))
    approval = _approve(spec)
    changed_spec = FunctionSpec(
        name="custom", provider="python", path=str(source), entrypoint="other"
    )

    with pytest.raises(PermissionError, match="entrypoint"):
        create_provider(changed_spec, approval=approval)


def test_changed_file_is_rejected_before_provider_creation(tmp_path: Path) -> None:
    source = tmp_path / "function.py"
    source.write_text(
        "def evaluate(values, context):\n    return 1\n", encoding="utf-8"
    )
    spec = FunctionSpec(name="custom", provider="python", path=str(source))
    approval = _approve(spec)
    source.write_text(
        "def evaluate(values, context):\n    return 2\n", encoding="utf-8"
    )

    with pytest.raises(PermissionError, match="changed after execution approval"):
        create_provider(spec, approval=approval)


def test_changed_file_after_provider_creation_is_rejected_before_worker(
    tmp_path: Path,
) -> None:
    source = tmp_path / "function.py"
    source.write_text(
        "def evaluate(values, context):\n    return 1\n", encoding="utf-8"
    )
    spec = FunctionSpec(name="custom", provider="python", path=str(source))
    provider = create_provider(spec, approval=_approve(spec))
    source.write_text(
        "def evaluate(values, context):\n    return 2\n", encoding="utf-8"
    )

    with pytest.raises(PermissionError, match="matches its approval"):
        provider.evaluate([0])


def test_missing_file_after_provider_creation_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "function.py"
    source.write_text(
        "def evaluate(values, context):\n    return 1\n", encoding="utf-8"
    )
    spec = FunctionSpec(name="custom", provider="python", path=str(source))
    provider = create_provider(spec, approval=_approve(spec))
    source.unlink()

    with pytest.raises(PermissionError, match="missing or unreadable"):
        provider.evaluate([0])


def test_worker_compiles_the_same_bytes_it_hashes(tmp_path: Path) -> None:
    source = tmp_path / "function.py"
    original = b"def evaluate(values, context):\n    return 7\n"
    source.write_bytes(original)
    digest = hashlib.sha256(original).hexdigest()

    namespace = load_approved_python(str(source), digest)
    source.write_text(
        "def evaluate(values, context):\n    return 9\n", encoding="utf-8"
    )

    assert namespace["evaluate"]([0], {}) == 7  # type: ignore[operator]
    with pytest.raises(PermissionError, match="changed before execution"):
        load_approved_python(str(source), digest)


def test_expression_provider_does_not_need_code_execution_approval() -> None:
    provider = create_provider(
        FunctionSpec(name="safe", provider="expression", expression="x + 1")
    )

    assert provider.evaluate([4]).value == 5


def test_catalog_requires_and_uses_nonserialized_approval(tmp_path: Path) -> None:
    source = tmp_path / "function.py"
    source.write_text(
        "def evaluate(values, context):\n    return values[0] * 2\n", encoding="utf-8"
    )
    spec = FunctionSpec(name="custom", provider="python", path=str(source))
    approval = _approve(spec)

    with pytest.raises(PermissionError, match="explicit user approval"):
        FunctionCatalog([spec])

    catalog = FunctionCatalog([spec], approvals={"custom": approval})
    assert catalog.call("custom", [3]).value == 6


def test_approval_is_not_serialized_into_function_spec(tmp_path: Path) -> None:
    source = tmp_path / "function.py"
    source.write_text(
        "def evaluate(values, context):\n    return 1\n", encoding="utf-8"
    )
    spec = FunctionSpec(name="custom", provider="python", path=str(source))
    approval = _approve(spec)
    assert approval.sha256 == hashlib.sha256(source.read_bytes()).hexdigest()
    stored = tmp_path / "function.json"
    save_spec(spec, stored)

    serialized = json.loads(stored.read_text(encoding="utf-8"))
    assert "approval" not in serialized
    assert "execution_approval" not in serialized
    assert load_spec(stored) == spec
    with pytest.raises(TypeError):
        FunctionSpec(**{**serialized, "execution_approval": True})
    stored.write_text(
        json.dumps({**serialized, "execution_approval": True}), encoding="utf-8"
    )
    with pytest.raises(TypeError, match="execution_approval"):
        load_spec(stored)


def test_native_provider_rejects_changed_approved_file(tmp_path: Path) -> None:
    executable = tmp_path / ("function.exe" if os.name == "nt" else "function")
    executable.write_bytes(b"approved native executable")
    if os.name != "nt":
        executable.chmod(0o700)
    spec = FunctionSpec(
        name="native",
        provider="cpp",
        path=str(executable),
        expected_sha256=hashlib.sha256(executable.read_bytes()).hexdigest(),
        allow_security_warnings=True,
    )
    provider = create_provider(spec, approval=_approve(spec))
    executable.write_bytes(b"changed native executable")

    with pytest.raises(PermissionError, match="matches its approval"):
        provider.evaluate([0])

    executable.unlink()
    with pytest.raises(PermissionError, match="missing or unreadable"):
        provider.evaluate([0])


def test_native_provider_executes_a_hash_verified_snapshot(tmp_path: Path) -> None:
    executable = tmp_path / ("function.exe" if os.name == "nt" else "function")
    approved_bytes = b"approved native executable"
    executable.write_bytes(approved_bytes)
    if os.name != "nt":
        executable.chmod(0o700)
    spec = FunctionSpec(
        name="native",
        provider="cpp",
        path=str(executable),
        expected_sha256=hashlib.sha256(approved_bytes).hexdigest(),
        allow_security_warnings=True,
    )
    provider = create_provider(spec, approval=_approve(spec))
    executed_bytes: list[bytes] = []

    def fake_run(
        command: list[str], **_kwargs: object
    ) -> subprocess.CompletedProcess[str]:
        executed_bytes.append(Path(command[0]).read_bytes())
        return subprocess.CompletedProcess(command, 0, '{"value":3}', "")

    with patch(
        "math_sim.user_functions.providers.subprocess.run", side_effect=fake_run
    ):
        assert provider.evaluate([0]).value == 3

    assert executed_bytes == [approved_bytes]
