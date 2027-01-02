"""Tk view for the RC cutoff frequency teaching topic."""

import tkinter as tk

from math_sim.engines.cutoff_frequency import cutoff_frequency
from math_sim.ui import theme


# {
#   責務: [_parse_field: 入力欄の文字列を正の有限な数値へ変える],
#   処理: [1: 数値として読む, 2: 有限で正か確認する, 3: 値を返す],
#   引数: [text: 入力欄の文字列, name: エラー文言に使う項目名],
#   戻り値: [倍精度値],
#   エラー: [数値でなければValueError、有限で正でなければValueError]
# }
def _parse_field(text, name: str) -> float:
    if not isinstance(text, str):
        raise TypeError("input must be text")
    try:
        value = float(text.strip())
    except ValueError as exc:
        raise ValueError(f"{name} must be a number") from exc
    if value != value or value in (float("inf"), float("-inf")) or value <= 0.0:
        raise ValueError(f"{name} must be a finite value greater than 0")
    return value


# {
#   責務: [CutoffFrequencyPage: RC 回路の遮断周波数と途中計算を表示する],
#   フィールド: [resistance: 抵抗の入力, capacitance: 静電容量の入力, result: 直近の結果]
# }
class CutoffFrequencyPage(tk.Frame):
    """Compute an RC cutoff frequency and show its three steps."""

    # {
    #   責務: [__init__: 入力欄と実行ボタン、表示欄を構築する],
    #   処理: [1: 抵抗と静電容量の入力欄を置く, 2: 実行ボタンを置く, 3: 表示欄を用意する],
    #   引数: [parent: 親ウィジェット, calculator: 計算を行う関数],
    #   戻り値: []
    # }
    def __init__(self, parent, calculator=cutoff_frequency):
        super().__init__(parent, bg=theme.BG)
        self._calculator = calculator
        self.resistance = tk.StringVar(value="1000")
        self.capacitance = tk.StringVar(value="0.000001")
        self.result = None
        tk.Label(self, text="Cutoff Frequency (RC)", bg=theme.BG, fg=theme.TEXT).pack(
            anchor="w"
        )
        for label, variable in (
            ("Resistance (ohm)", self.resistance),
            ("Capacitance (F)", self.capacitance),
        ):
            row = tk.Frame(self, bg=theme.BG)
            row.pack(fill="x")
            tk.Label(row, text=label, bg=theme.BG, fg=theme.TEXT).pack(side="left")
            tk.Entry(row, textvariable=variable).pack(side="left")
        tk.Button(self, text="Calculate", command=self.run).pack(anchor="w")
        self.output = tk.Label(
            self, bg=theme.BG, fg=theme.TEXT, justify="left", wraplength=700
        )
        self.output.pack(anchor="w")

    # {
    #   責務: [run: 入力を計算して結果と3段階の途中計算を表示する],
    #   処理: [1: 入力を読む, 2: エンジンで計算する, 3: 結果と途中計算を並べる],
    #   引数: [],
    #   戻り値: []
    # }
    def run(self):
        """Compute the cutoff frequency and show the formula steps."""
        try:
            resistance = _parse_field(self.resistance.get(), "Resistance (ohm)")
            capacitance = _parse_field(self.capacitance.get(), "Capacitance (F)")
            result = self._calculator(resistance, capacitance)
            # 表示で必要な属性が欠けている場合も例外を画面へ出す
            lines = [
                f"f_c = {result.cutoff_hz:g} {result.unit}",
                f"tau = {result.time_constant:g} s",
                f"omega_c = {result.angular_cutoff:g} rad/s",
            ]
            lines.extend(
                f"{step.formula}: {step.substitution} = {step.value:g} {step.unit}"
                for step in result.steps
            )
        except (ValueError, TypeError, RuntimeError, AttributeError) as exc:
            self.result = None
            self.output.configure(text=str(exc))
            return
        self.result = result
        self.output.configure(text="\n".join(lines))
