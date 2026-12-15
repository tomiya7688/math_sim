from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from math_sim.user_functions.contracts import FunctionSpec
from math_sim.user_functions.security import SecurityReport, enforce_security

ExecutionPermission = Literal["execute_as_current_user"]
_APPROVAL_ISSUER = object()


# {
#   責務: [
#     ExecutionApproval: 明示承認された任意コード実行の不変な根拠を保持する
#   ],
#   フィールド: [
#     provider: 承認対象のprovider,
#     path: 承認時に正規化したファイルパス,
#     sha256: 承認対象ファイルの内容hash,
#     entrypoint: Pythonで呼び出す承認済み関数名,
#     permissions: ユーザーが許可した実行権限
#   ]
# }
@dataclass(frozen=True, slots=True, init=False)
class ExecutionApproval:
    provider: str
    path: str
    sha256: str
    entrypoint: str
    permissions: frozenset[ExecutionPermission]

    # {
    #   責務: [__init__: 内部issuerが承認capabilityの不変フィールドを初期化する],
    #   処理: [1: issuerを検証する, 2: provider・path・hash・entrypoint・権限を固定する],
    #   引数: [承認束縛値とissuer],
    #   戻り値: []
    # }
    def __init__(
        self,
        provider: str,
        path: str,
        sha256: str,
        entrypoint: str,
        permissions: frozenset[ExecutionPermission],
        *,
        _issuer: object,
    ) -> None:
        if _issuer is not _APPROVAL_ISSUER:
            raise TypeError(
                "ExecutionApproval can only be issued by authorize_user_code"
            )
        object.__setattr__(self, "provider", provider)
        object.__setattr__(self, "path", path)
        object.__setattr__(self, "sha256", sha256)
        object.__setattr__(self, "entrypoint", entrypoint)
        object.__setattr__(self, "permissions", permissions)


# {
#   責務: [
#     authorize_user_code: 信頼されたUI確認後にファイル内容へ結び付く実行承認を発行する
#   ],
#   処理: [
#     1: arbitrary-code providerと静的検査結果を確認する,
#     2: 確認関数がユーザー承認を返した場合だけ実体hashを記録する,
#     3: provider・正規化パス・hash・権限を持つ承認capabilityを返す
#   ],
#   引数: [spec: 実行対象の仕様, confirm: 信頼されたUIの明示確認関数],
#   戻り値: [approval: FunctionSpecとは別に保持する実行承認],
#   エラー: [expression provider・拒否・欠落hashではPermissionError]
# }
def authorize_user_code(
    spec: FunctionSpec,
    *,
    confirm: Callable[[FunctionSpec, SecurityReport], bool],
) -> ExecutionApproval:
    spec.validate()
    if spec.provider not in {"python", "cpp"}:
        raise PermissionError(
            "Execution approval is only for Python and native providers"
        )
    report = enforce_security(spec)
    if not report.path or not report.sha256:
        raise PermissionError(
            "Cannot approve a missing or unreadable user-function file"
        )
    if not confirm(spec, report):
        raise PermissionError("User did not approve execution of this code")
    return ExecutionApproval(
        provider=spec.provider,
        path=str(Path(report.path).resolve()),
        sha256=report.sha256.lower(),
        entrypoint=spec.entrypoint,
        permissions=frozenset({"execute_as_current_user"}),
        _issuer=_APPROVAL_ISSUER,
    )


# {
#   責務: [
#     verify_execution_approval: 実行承認とFunctionSpecの主体・ファイル同一性を照合する
#   ],
#   処理: [
#     1: 正規化pathとproviderおよび実行権限を比較する,
#     2: 起動直前に読み取ったバイト列のSHA-256を承認値と比較する
#   ],
#   引数: [spec: 実行仕様, approval: UIから渡されたcapability, source: 起動対象のbytes],
#   戻り値: [None],
#   エラー: [欠落・変更・主体不一致の場合はPermissionError]
# }
def verify_execution_approval(
    spec: FunctionSpec,
    approval: ExecutionApproval | None,
    source: bytes | None = None,
) -> None:
    if approval is None:
        raise PermissionError("Python/native execution requires explicit user approval")
    if spec.provider not in {"python", "cpp"}:
        raise PermissionError(
            "Execution approval cannot authorize expression providers"
        )
    if not spec.path:
        raise PermissionError("Approved user-function file is missing")
    if (
        approval.provider != spec.provider
        or approval.path != str(Path(spec.path).resolve())
        or approval.entrypoint != spec.entrypoint
    ):
        raise PermissionError(
            "Execution approval does not match this provider, file path, and entrypoint"
        )
    if approval.permissions != frozenset({"execute_as_current_user"}):
        raise PermissionError(
            "Execution approval does not grant the required permission"
        )
    if source is not None and hashlib.sha256(source).hexdigest() != approval.sha256:
        raise PermissionError(
            "User-function file changed or no longer matches its approval"
        )
