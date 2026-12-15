from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Protocol

from math_sim.user_functions.approval import (
    ExecutionApproval,
    verify_execution_approval,
)
from math_sim.user_functions.contracts import FunctionResponse, FunctionSpec
from math_sim.user_functions.expression import compile_expression
from math_sim.user_functions.security import enforce_security


class FunctionProvider(Protocol):
    # {
    #   責務: [evaluate: 1行評価を提供するprovider契約を定義する],
    #   処理: [1: valuesとcontextからFunctionResponseを返す],
    #   引数: [values: 入力値, context: 任意context],
    #   戻り値: [FunctionResponse]
    # }
    def evaluate(
        self, values: list[float], context: dict[str, Any] | None = None
    ) -> FunctionResponse: ...

    # {
    #   責務: [evaluate_many: 複数行評価を提供するprovider契約を定義する],
    #   処理: [1: rowsをまとめて評価する],
    #   引数: [rows: 入力行, context: 任意context],
    #   戻り値: [行ごとの数値結果list]
    # }
    def evaluate_many(
        self, rows: list[list[float]], context: dict[str, Any] | None = None
    ) -> list[float]: ...


def _encoded_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def _check_request_limits(spec: FunctionSpec, request: dict[str, Any]) -> str:
    rows = request.get("rows")
    if isinstance(rows, list) and len(rows) > spec.max_batch_rows:
        raise ValueError(
            f"batch contains {len(rows)} rows; limit is {spec.max_batch_rows}"
        )
    encoded = _encoded_json(request)
    size = len(encoded.encode("utf-8"))
    if size > spec.max_request_bytes:
        raise ValueError(
            f"user-function request is {size} bytes; limit is {spec.max_request_bytes}"
        )
    return encoded


def _decode_response(spec: FunctionSpec, stdout: str) -> dict[str, Any]:
    size = len(stdout.encode("utf-8"))
    if size > spec.max_response_bytes:
        raise ValueError(
            f"user-function response is {size} bytes; limit is {spec.max_response_bytes}"
        )
    payload = json.loads(stdout)
    if not isinstance(payload, dict):
        raise TypeError("user-function response must be a JSON object")
    return payload


class ExpressionProvider:
    def __init__(self, spec: FunctionSpec) -> None:
        spec.validate()
        if spec.provider != "expression":
            raise ValueError("ExpressionProvider requires expression spec")
        self._spec = spec
        self._fn = compile_expression(spec.expression or "")

    # {
    #   責務: [evaluate: safe expressionを1行分評価する],
    #   処理: [1: compile済みexpressionへvaluesを渡す],
    #   引数: [values: 入力値, context: 任意context],
    #   戻り値: [FunctionResponse]
    # }
    def evaluate(
        self, values: list[float], context: dict[str, Any] | None = None
    ) -> FunctionResponse:
        return FunctionResponse(value=self._fn(values))

    # {
    #   責務: [evaluate_many: safe expressionを複数行評価する],
    #   処理: [1: batch上限を確認する, 2: 各行を評価する],
    #   引数: [rows: 入力行, context: 任意context],
    #   戻り値: [行ごとの数値結果list],
    #   エラー: [batch上限超過でValueError]
    # }
    def evaluate_many(
        self, rows: list[list[float]], context: dict[str, Any] | None = None
    ) -> list[float]:
        if len(rows) > self._spec.max_batch_rows:
            raise ValueError(
                f"batch contains {len(rows)} rows; limit is {self._spec.max_batch_rows}"
            )
        return [self._fn(row) for row in rows]


def _python_worker_command(config: str) -> list[str]:
    worker_name = (
        "math_sim_function_worker.exe"
        if sys.platform.startswith("win")
        else "math_sim_function_worker"
    )
    packaged = Path(sys.executable).resolve().parent / "engines" / worker_name
    if packaged.exists():
        return [str(packaged), config]
    return [sys.executable, "-m", "math_sim.user_functions.worker", config]


class PythonProvider:
    # {
    #   責務: [__init__: 静的検査と明示実行承認を検証する],
    #   処理: [1: providerを確認する, 2: 検査結果とcapabilityを照合する],
    #   引数: [spec: Python関数仕様, approval: 信頼されたUIが発行した承認capability],
    #   戻り値: [],
    #   エラー: [未承認・変更済み・critical所見ではPermissionError]
    # }
    def __init__(
        self, spec: FunctionSpec, approval: ExecutionApproval | None = None
    ) -> None:
        spec.validate()
        if spec.provider != "python":
            raise ValueError("PythonProvider requires python spec")
        report = enforce_security(spec)
        verify_execution_approval(spec, approval)
        assert approval is not None
        if report.sha256 != approval.sha256:
            raise PermissionError("User-function file changed after execution approval")
        self._spec = spec
        self._approval = approval

    # {
    #   責務: [PythonProvider._run: 承認済みPythonコードをworkerで評価する],
    #   処理: [1: 入力上限を検査する, 2: 承認hashをworkerへ渡す, 3: 結果を検査して返す],
    #   引数: [request: 評価要求],
    #   戻り値: [payload: workerのJSON応答],
    #   エラー: [変更・欠落したファイル、timeout、異常終了、形式不正を送出する]
    # }
    def _run(self, request: dict[str, Any]) -> dict[str, Any]:
        assert self._approval is not None
        try:
            source = Path(self._approval.path).read_bytes()
        except OSError as exc:
            raise PermissionError(
                "Approved Python file is missing or unreadable"
            ) from exc
        verify_execution_approval(self._spec, self._approval, source)
        config = _encoded_json(
            {
                "path": self._approval.path,
                "entrypoint": self._spec.entrypoint,
                "expected_sha256": self._approval.sha256,
            }
        )
        request_text = _check_request_limits(self._spec, request)
        completed = subprocess.run(
            _python_worker_command(config),
            input=request_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=self._spec.timeout_seconds,
            check=True,
        )
        return _decode_response(self._spec, completed.stdout)

    # {
    #   責務: [evaluate: 承認済みPython関数を1行分評価する],
    #   処理: [1: workerへ入力を送り応答を検証する],
    #   引数: [values: 入力値, context: 任意context],
    #   戻り値: [FunctionResponse]
    # }
    def evaluate(
        self, values: list[float], context: dict[str, Any] | None = None
    ) -> FunctionResponse:
        payload = self._run({"values": values, "context": context or {}})
        if "value" not in payload:
            raise ValueError("user-function response is missing 'value'")
        return FunctionResponse(
            value=payload["value"], metadata=payload.get("metadata", {})
        )

    # {
    #   責務: [evaluate_many: 承認済みPython関数を複数行評価する],
    #   処理: [1: workerへbatchを送り件数と型を確認する],
    #   引数: [rows: 入力行, context: 任意context],
    #   戻り値: [行ごとの数値結果list],
    #   エラー: [応答件数不一致でValueError]
    # }
    def evaluate_many(
        self, rows: list[list[float]], context: dict[str, Any] | None = None
    ) -> list[float]:
        payload = self._run({"rows": rows, "context": context or {}})
        values = payload.get("values")
        if not isinstance(values, list) or len(values) != len(rows):
            raise ValueError("batch response must contain one value for each input row")
        return [float(v) for v in values]


class CppProvider:
    """Execute a standalone native function process using JSON stdin/stdout."""

    # {
    #   責務: [__init__: 静的検査と明示実行承認を検証する],
    #   処理: [1: providerを確認する, 2: 検査結果とcapabilityを照合する],
    #   引数: [spec: native関数仕様, approval: 信頼されたUIが発行した承認capability],
    #   戻り値: [],
    #   エラー: [未承認・変更済み・critical所見ではPermissionError]
    # }
    def __init__(
        self, spec: FunctionSpec, approval: ExecutionApproval | None = None
    ) -> None:
        spec.validate()
        if spec.provider != "cpp":
            raise ValueError("CppProvider requires cpp spec")
        report = enforce_security(spec)
        verify_execution_approval(spec, approval)
        assert approval is not None
        if report.sha256 != approval.sha256:
            raise PermissionError("Native executable changed after execution approval")
        self._spec = spec
        self._approval = approval

    # {
    #   責務: [CppProvider._run: 承認済みnativeバイナリのsnapshotを起動する],
    #   処理: [1: 承認対象bytesを読み取る, 2: hashを照合して一時snapshotを作る, 3: snapshotを起動する],
    #   引数: [request: 評価要求],
    #   戻り値: [payload: workerのJSON応答],
    #   エラー: [変更・欠落したファイル、timeout、異常終了、形式不正を送出する]
    # }
    def _run(self, request: dict[str, Any]) -> dict[str, Any]:
        request_text = _check_request_limits(self._spec, request)
        assert self._approval is not None
        try:
            source = Path(self._approval.path).read_bytes()
        except OSError as exc:
            raise PermissionError(
                "Approved native executable is missing or unreadable"
            ) from exc
        verify_execution_approval(self._spec, self._approval, source)
        with tempfile.TemporaryDirectory(
            prefix="math-sim-approved-native-"
        ) as directory:
            executable = Path(directory) / (
                "function" + Path(self._approval.path).suffix
            )
            executable.write_bytes(source)
            if os.name != "nt":
                executable.chmod(0o700)
            if executable.read_bytes() != source:
                raise PermissionError(
                    "Could not preserve the approved native executable snapshot"
                )
            completed = subprocess.run(
                [str(executable)],
                input=request_text,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=self._spec.timeout_seconds,
                check=True,
            )
        return _decode_response(self._spec, completed.stdout)

    # {
    #   責務: [evaluate: 承認済みnative関数を1行分評価する],
    #   処理: [1: snapshot executableへ入力を送り応答を検証する],
    #   引数: [values: 入力値, context: 任意context],
    #   戻り値: [FunctionResponse]
    # }
    def evaluate(
        self, values: list[float], context: dict[str, Any] | None = None
    ) -> FunctionResponse:
        payload = self._run({"values": values, "context": context or {}})
        if "value" not in payload:
            raise ValueError("user-function response is missing 'value'")
        return FunctionResponse(
            value=payload["value"], metadata=payload.get("metadata", {})
        )

    # {
    #   責務: [evaluate_many: 承認済みnative関数を複数行評価する],
    #   処理: [1: snapshot executableへbatchを送り件数と型を確認する],
    #   引数: [rows: 入力行, context: 任意context],
    #   戻り値: [行ごとの数値結果list],
    #   エラー: [応答件数不一致でValueError]
    # }
    def evaluate_many(
        self, rows: list[list[float]], context: dict[str, Any] | None = None
    ) -> list[float]:
        payload = self._run({"rows": rows, "context": context or {}})
        values = payload.get("values")
        if not isinstance(values, list) or len(values) != len(rows):
            raise ValueError("batch response must contain one value for each input row")
        return [float(v) for v in values]


# {
#   責務: [create_provider: provider種別に対応する評価実装を作る],
#   処理: [1: safe expressionは承認なしで作る, 2: Python/nativeには別引数の実行承認を渡す],
#   引数: [spec: 関数仕様, approval: 任意コード向けの非serializable capability],
#   戻り値: [provider: 関数評価インターフェース],
#   エラー: [任意コードproviderに有効な承認がない場合はPermissionError]
# }
def create_provider(
    spec: FunctionSpec, *, approval: ExecutionApproval | None = None
) -> FunctionProvider:
    if spec.provider == "expression":
        return ExpressionProvider(spec)
    if spec.provider == "python":
        return PythonProvider(spec, approval)
    if spec.provider == "cpp":
        return CppProvider(spec, approval)
    raise ValueError(f"unknown provider: {spec.provider}")
