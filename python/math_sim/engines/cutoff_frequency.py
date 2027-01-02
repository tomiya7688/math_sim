from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from math_sim.runtime import EngineProcess

_ENGINE = EngineProcess("cutoff_frequency")
_STEP_FIELDS = ("id", "formula", "substitution", "value", "unit")


# {
#   責務: [CutoffStep: 遮断周波数の1段階の計算を保持する],
#   フィールド: [id: 段階の識別子, formula: 公式, substitution: 代入, value: 値, unit: 単位]
# }
@dataclass(frozen=True)
class CutoffStep:
    id: str
    formula: str
    substitution: str
    value: float
    unit: str


# {
#   責務: [CutoffFrequencyResult: 遮断周波数の結果と途中計算を保持する],
#   フィールド: [
#     resistance: 抵抗,
#     capacitance: 静電容量,
#     time_constant: 時定数,
#     angular_cutoff: 角周波数,
#     cutoff_hz: 遮断周波数,
#     unit: 結果の単位,
#     steps: 途中計算の列
#   ]
# }
@dataclass(frozen=True)
class CutoffFrequencyResult:
    resistance: float
    capacitance: float
    time_constant: float
    angular_cutoff: float
    cutoff_hz: float
    unit: str
    steps: tuple[CutoffStep, ...]


# {
#   責務: [_positive_number: 正の有限な数値であることを確認する],
#   処理: [1: 数値型か確認する, 2: 有限で正か確認する, 3: 値を返す],
#   引数: [value: 確認する値, name: エラー文言に使う名前],
#   戻り値: [確認済みの数値],
#   エラー: [数値型でなければTypeError、有限で正でなければValueError]
# }
def _positive_number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number")
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise ValueError(f"{name} must be a finite value greater than 0")
    return number


# {
#   責務: [_finite_number: エンジンの数値項目が有限か確認して返す],
#   処理: [1: 数値型か確認する, 2: 有限か確認する, 3: 倍精度で返す],
#   引数: [payload: 項目を持つ辞書, name: 項目名],
#   戻り値: [有限の倍精度値],
#   エラー: [項目が無い、型違い、有限でない場合はRuntimeError]
# }
def _finite_number(payload: dict[str, Any], name: str) -> float:
    value = payload.get(name)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RuntimeError(f"engine returned an invalid {name}")
    number = float(value)
    if not math.isfinite(number):
        raise RuntimeError(f"engine returned a non-finite {name}")
    return number


# {
#   責務: [_text: エンジンの文字列項目を確認して返す],
#   処理: [1: 文字列型か確認する, 2: 値を返す],
#   引数: [payload: 項目を持つ辞書, name: 項目名],
#   戻り値: [文字列],
#   エラー: [項目が無い、文字列でない場合はRuntimeError]
# }
def _text(payload: dict[str, Any], name: str) -> str:
    value = payload.get(name)
    if not isinstance(value, str) or not value:
        raise RuntimeError(f"engine returned an invalid {name}")
    return value


# {
#   責務: [_parse_result: エンジンの JSON を結果へ変換する],
#   処理: [1: 必須項目の型を確認する, 2: 途中計算の列を読む, 3: 結果を作る],
#   引数: [payload: エンジンが返した JSON オブジェクト],
#   戻り値: [結果],
#   エラー: [項目の不足や型違いはRuntimeError]
# }
def _parse_result(payload: dict[str, Any]) -> CutoffFrequencyResult:
    if not isinstance(payload, dict):
        raise RuntimeError("engine payload must be an object")
    if payload.get("simulation") != "cutoff_frequency":
        raise RuntimeError("engine returned an unexpected simulation name")
    raw_steps = payload.get("steps")
    if not isinstance(raw_steps, list) or not raw_steps:
        raise RuntimeError("engine returned an unexpected step list")
    steps = []
    for step in raw_steps:
        if not isinstance(step, dict) or set(step) != set(_STEP_FIELDS):
            raise RuntimeError("engine returned an unexpected step shape")
        steps.append(
            CutoffStep(
                id=_text(step, "id"),
                formula=_text(step, "formula"),
                substitution=_text(step, "substitution"),
                value=_finite_number(step, "value"),
                unit=_text(step, "unit"),
            )
        )
    return CutoffFrequencyResult(
        resistance=_finite_number(payload, "resistance"),
        capacitance=_finite_number(payload, "capacitance"),
        time_constant=_finite_number(payload, "time_constant"),
        angular_cutoff=_finite_number(payload, "angular_cutoff"),
        cutoff_hz=_finite_number(payload, "cutoff_hz"),
        unit=_text(payload, "unit"),
        steps=tuple(steps),
    )


# {
#   責務: [cutoff_frequency: RC 回路の遮断周波数をネイティブエンジンで求める],
#   処理: [1: 入力を検査する, 2: エンジンへ渡す, 3: 結果と途中計算を返す],
#   引数: [resistance: 抵抗（オーム）, capacitance: 静電容量（ファラド）],
#   戻り値: [遮断周波数の結果],
#   エラー: [数値型でなければTypeError、正の有限値でなければValueError、エラー応答はRuntimeError]
# }
def cutoff_frequency(resistance: float, capacitance: float) -> CutoffFrequencyResult:
    """Compute the RC cutoff frequency through the native engine."""
    ohms = _positive_number(resistance, "resistance")
    farads = _positive_number(capacitance, "capacitance")
    payload = _ENGINE.run_json(
        ["--resistance", str(ohms), "--capacitance", str(farads)]
    )
    return _parse_result(payload)
