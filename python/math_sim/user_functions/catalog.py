from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from math_sim.user_functions.approval import ExecutionApproval
from math_sim.user_functions.contracts import FunctionSpec
from math_sim.user_functions.providers import FunctionProvider, create_provider


class FunctionCatalog:
    """Common catalog for editor expressions, Python files, and native executables."""

    # {
    #   責務: [__init__: specと対応する承認capabilityでcatalogを初期化する],
    #   処理: [1: 内部mapを初期化する, 2: 各specに個別承認を添えて登録する],
    #   引数: [specs: 関数仕様一覧, approvals: spec名ごとの非serializable実行承認],
    #   戻り値: []
    # }
    def __init__(
        self,
        specs: Iterable[FunctionSpec] = (),
        *,
        approvals: Mapping[str, ExecutionApproval] | None = None,
    ) -> None:
        self._specs: dict[str, FunctionSpec] = {}
        self._providers: dict[str, FunctionProvider] = {}
        approvals_by_name = approvals or {}
        for item in specs:
            self.add(item, approval=approvals_by_name.get(item.name.strip()))

    # {
    #   責務: [add: specと実行承認を検証してcatalogへ登録する],
    #   処理: [1: specを検証する, 2: providerを作る, 3: specとproviderを保存する],
    #   引数: [spec: 関数仕様, approval: 任意コードprovider用の承認capability],
    #   戻り値: [],
    #   エラー: [不正specまたは未承認Python/native providerでは失敗する]
    # }
    def add(
        self, spec: FunctionSpec, *, approval: ExecutionApproval | None = None
    ) -> None:
        spec.validate()
        name = spec.name.strip()
        provider = create_provider(spec, approval=approval)
        self._specs[name] = spec
        self._providers[name] = provider

    # {
    #   責務: [remove: specとproviderを名前でcatalogから削除する],
    #   処理: [1: 両方のmapから指定名を除去する],
    #   引数: [name: 関数名],
    #   戻り値: []
    # }
    def remove(self, name: str) -> None:
        self._specs.pop(name, None)
        self._providers.pop(name, None)

    # {
    #   責務: [names: 登録済み関数名のtupleを返す],
    #   処理: [1: spec mapのkeyをsortする],
    #   引数: [],
    #   戻り値: [関数名tuple]
    # }
    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._specs.keys()))

    # {
    #   責務: [spec: 名前に対応するFunctionSpecを返す],
    #   処理: [1: spec mapから名前を参照する],
    #   引数: [name: 関数名],
    #   戻り値: [FunctionSpec],
    #   エラー: [未登録名はKeyError]
    # }
    def spec(self, name: str) -> FunctionSpec:
        return self._specs[name]

    # {
    #   責務: [call: 登録済みproviderを1入力分評価する],
    #   処理: [1: 名前に対応するproviderのevaluateを呼ぶ],
    #   引数: [name: 関数名, values: 入力, context: 任意context],
    #   戻り値: [FunctionResponse]
    # }
    def call(
        self, name: str, values: list[float], context: dict[str, Any] | None = None
    ):
        return self._providers[name].evaluate(values, context)

    # {
    #   責務: [call_many: 登録済みproviderを複数入力分評価する],
    #   処理: [1: 名前に対応するproviderのevaluate_manyを呼ぶ],
    #   引数: [name: 関数名, rows: 入力行, context: 任意context],
    #   戻り値: [行ごとの数値結果list]
    # }
    def call_many(
        self, name: str, rows: list[list[float]], context: dict[str, Any] | None = None
    ) -> list[float]:
        return self._providers[name].evaluate_many(rows, context)
