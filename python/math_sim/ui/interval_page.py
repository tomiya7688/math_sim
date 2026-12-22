"""Tk view for two-column confidence intervals."""

import json
import tkinter as tk

from math_sim.application.data_interval import DataIntervalCommand
from math_sim.ui import theme


# {
#   責務: [IntervalPage: 二列の平均差の信頼区間を表示する],
#   フィールド: [data: JSON入力, output: 計算結果]
# }
class IntervalPage(tk.Frame):
    """Enter two columns and display their confidence interval."""

    # {
    #   責務: [__init__: 入力と結果表示を構築する],
    #   処理: [1: 入力欄と操作を配置する],
    #   引数: [parent: 親ウィジェット],
    #   戻り値: []
    # }
    def __init__(self, parent):
        super().__init__(parent, bg=theme.BG)
        self.dataset_id = tk.StringVar(value="local")
        self.first = tk.StringVar(value="before")
        self.second = tk.StringVar(value="after")
        self.mode = tk.StringVar(value="paired")
        self.confidence = tk.StringVar(value="0.95")
        tk.Label(
            self, text="Mean Difference Interval", bg=theme.BG, fg=theme.TEXT
        ).pack(anchor="w")
        for label, variable in (
            ("Dataset ID", self.dataset_id),
            ("First column", self.first),
            ("Second column", self.second),
            ("Confidence", self.confidence),
        ):
            row = tk.Frame(self, bg=theme.BG)
            row.pack(fill="x")
            tk.Label(
                row, text=label, bg=theme.BG, fg=theme.TEXT, width=16, anchor="w"
            ).pack(side="left")
            tk.Entry(row, textvariable=variable).pack(side="left")
        tk.OptionMenu(self, self.mode, "paired", "independent").pack(anchor="w")
        self.data = tk.Text(self, height=6)
        self.data.insert("1.0", '{"before": [10, 20, 30], "after": [12, 21, 34]}')
        self.data.pack(fill="x")
        tk.Button(self, text="Calculate interval", command=self.run).pack(anchor="w")
        self.output = tk.Label(self, bg=theme.BG, fg=theme.TEXT, justify="left")
        self.output.pack(anchor="w")

    # {
    #   責務: [run: 入力を検証し区間を表示する],
    #   処理: [1: JSONを読む, 2: コマンドを実行して結果を表示する],
    #   引数: [],
    #   戻り値: []
    # }
    def run(self):
        """Calculate only when requested and display validation errors."""
        try:
            data = json.loads(self.data.get("1.0", "end"))
            if not isinstance(data, dict) or any(
                not isinstance(v, list) for v in data.values()
            ):
                raise ValueError("Expected an object of column arrays")
            result = DataIntervalCommand(lambda _: data).execute(
                self.dataset_id.get(),
                self.first.get(),
                self.second.get(),
                mode=self.mode.get(),
                confidence=float(self.confidence.get()),
            )
            interval = result.interval
            difference = (
                interval.mean if result.mode == "paired" else interval.difference
            )
            self.output.configure(
                text=(
                    f"{result.first} − {result.second}: {difference:g}\n"
                    f"Confidence {interval.confidence:g}: [{interval.lower:g}, {interval.upper:g}]\n"
                    f"Degrees of freedom: {interval.degrees_of_freedom:g}"
                )
            )
        except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
            self.output.configure(text=str(exc))
