from dataclasses import replace

import pytest

from math_sim.application.user_functions import UserFunctionService
from math_sim.user_functions.contracts import FunctionSpec


def test_service_requires_confirmation_and_rejects_changed_source(tmp_path):
    source = tmp_path / "custom.py"
    source.write_text(
        "def evaluate(values, context):\n    return values[0]\n", encoding="utf-8"
    )
    spec = FunctionSpec(name="custom", provider="python", path=str(source))
    service = UserFunctionService()
    report = service.inspect(spec)
    assert report.sha256 and not report.critical
    with pytest.raises(PermissionError):
        service.approve(spec, warnings_acknowledged=False, confirm=lambda *_: False)
    reviewed, approval = service.approve(
        spec, warnings_acknowledged=False, confirm=lambda *_: True
    )
    source.write_text(
        "def evaluate(values, context):\n    return 2\n", encoding="utf-8"
    )
    with pytest.raises(PermissionError):
        service.integrate(reviewed, approval, 0, 1, 10, 1)
    with pytest.raises(PermissionError):
        service.integrate(replace(reviewed, entrypoint="other"), approval, 0, 1, 10, 1)


def test_service_does_not_approve_critical_findings(tmp_path):
    source = tmp_path / "custom.py"
    source.write_text("import subprocess\n", encoding="utf-8")
    spec = FunctionSpec(name="custom", provider="python", path=str(source))
    with pytest.raises(PermissionError):
        UserFunctionService().approve(
            spec, warnings_acknowledged=True, confirm=lambda *_: True
        )
