"""Tk view for named Holm multiple comparisons."""

import json
import tkinter as tk

from math_sim.application.data_holm_adjustment import DataHolmAdjustmentCommand
from math_sim.application.holm_history import HolmHistoryCommand
from math_sim.ui import theme


# {
#   責務: [HolmPage: 名前付き比較族の補正結果を表示する],
#   フィールド: [family_name: 比較族名, alpha: 有意水準, data: JSON入力],
# }
class HolmPage(tk.Frame):
    """Enter named p-values and display their Holm adjustments."""

    # {
    #   責務: [__init__: 入力欄と結果表示を構築する],
    #   処理: [1: 入力欄と操作を配置する],
    #   引数: [parent: 親ウィジェット],
    #   戻り値: [],
    # }
    def __init__(self, parent):
        super().__init__(parent, bg=theme.BG)
        self.family_name = tk.StringVar(value="local")
        self.alpha = tk.StringVar(value="0.05")
        self.include_history = tk.BooleanVar(value=False)
        self.history_record = None
        tk.Label(self, text="Holm Adjustment", bg=theme.BG, fg=theme.TEXT).pack(
            anchor="w"
        )
        for label, variable in (
            ("Family name", self.family_name),
            ("Alpha", self.alpha),
        ):
            row = tk.Frame(self, bg=theme.BG)
            row.pack(fill="x")
            tk.Label(
                row, text=label, bg=theme.BG, fg=theme.TEXT, width=16, anchor="w"
            ).pack(side="left")
            tk.Entry(row, textvariable=variable).pack(side="left")
        self.data = tk.Text(self, height=6)
        self.data.insert("1.0", '[["A", 0.01], ["B", 0.04]]')
        self.data.pack(fill="x")
        tk.Checkbutton(
            self, text="Include history in result", variable=self.include_history
        ).pack(anchor="w")
        tk.Button(self, text="Adjust p-values", command=self.run).pack(anchor="w")
        output_frame = tk.Frame(self, bg=theme.BG)
        output_frame.pack(fill="both", expand=True)
        self.output = tk.Text(output_frame, height=8, wrap="word", state="disabled")
        scrollbar = tk.Scrollbar(output_frame, command=self.output.yview)
        self.output.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.output.pack(side="left", fill="both", expand=True)

    # {
    #   責務: [_set_output: 読み取り専用の結果表示を更新する],
    #   処理: [1: 表示を一時的に有効にして本文を置換する],
    #   引数: [text: 表示内容],
    #   戻り値: [],
    # }
    def _set_output(self, text):
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)
        self.output.configure(state="disabled")

    # {
    #   責務: [run: 比較族を補正して結果を表示する],
    #   処理: [1: JSONを読む, 2: 補正して結果またはエラーを表示する],
    #   引数: [],
    #   戻り値: [],
    # }
    def run(self):
        """Calculate on request, clearing any previous history on failure."""
        self.history_record = None
        try:
            comparisons = json.loads(self.data.get("1.0", "end"))
            if not isinstance(comparisons, list):
                raise ValueError("Expected an array of [name, p-value] pairs")
            command = DataHolmAdjustmentCommand()
            records = []
            if self.include_history.get():
                command = HolmHistoryCommand(command, records.append)
            result = command.execute(
                self.family_name.get(), comparisons, alpha=float(self.alpha.get())
            )
            if records:
                self.history_record = records[0]
            lines = [f"{result.family_name} (alpha={result.adjustment.alpha!r})"]
            for comparison in result.adjustment.comparisons:
                decision = "reject" if comparison.reject else "do not reject"
                lines.append(
                    f"{comparison.name}: p={comparison.raw_p_value!r}, "
                    f"adjusted={comparison.adjusted_p_value!r}, {decision}"
                )
            if self.history_record is not None:
                lines.append(
                    "History: " + json.dumps(self.history_record, allow_nan=False)
                )
            self._set_output("\n".join(lines))
        except (ValueError, TypeError, OverflowError, RecursionError) as exc:
            self._set_output(str(exc))
