"""Tk view for explicitly entered numeric data."""

import json
import tkinter as tk

from math_sim.application.data_describe import DataDescribeCommand
from math_sim.summary_presentation import present_summary
from math_sim.ui import theme


# {
#   責務: [DescribePage: 入力した数値列の統計を表示する],
#   フィールド: [data: JSON入力, graph: 代表値のグラフ]
# }
class DescribePage(tk.Frame):
    """Describe explicitly entered data without accessing files."""

    # {
    #   責務: [__init__: 統計入力と表示の画面を構築する],
    #   処理: [1: 入力欄と結果表示を配置する],
    #   引数: [parent: 親ウィジェット],
    #   戻り値: []
    # }
    def __init__(self, parent):
        super().__init__(parent, bg=theme.BG)
        self.dataset_id = tk.StringVar(value="local")
        self.column = tk.StringVar(value="score")
        self.research = tk.BooleanVar(value=False)
        tk.Label(self, text="Data Summary", bg=theme.BG, fg=theme.TEXT).pack(anchor="w")
        for label, variable in (
            ("Dataset ID", self.dataset_id),
            ("Column", self.column),
        ):
            row = tk.Frame(self, bg=theme.BG)
            row.pack(fill="x")
            tk.Label(row, text=label, bg=theme.BG, fg=theme.TEXT).pack(side="left")
            tk.Entry(row, textvariable=variable).pack(side="left")
        self.data = tk.Text(self, height=5)
        self.data.insert("1.0", '{"score": [10, 20, 30, null]}')
        self.data.pack(fill="x")
        tk.Checkbutton(
            self, text="Research details", variable=self.research, command=self.run
        ).pack(anchor="w")
        tk.Button(self, text="Describe", command=self.run).pack(anchor="w")
        self.output = tk.Label(self, bg=theme.BG, fg=theme.TEXT, justify="left")
        self.output.pack(anchor="w")
        self.graph = tk.Canvas(self, height=120, bg=theme.PANEL)
        self.graph.pack(fill="x")
        self.graph.bind("<Configure>", lambda _: self.run())

    # {
    #   責務: [run: 入力を集計して表示を更新する],
    #   処理: [1: 入力を検証する, 2: 統計とグラフを表示する],
    #   引数: [],
    #   戻り値: []
    # }
    def run(self):
        self.graph.delete("all")
        try:
            data = json.loads(self.data.get("1.0", "end"))
            if not isinstance(data, dict) or any(
                not isinstance(v, list) for v in data.values()
            ):
                raise ValueError("Expected an object of column arrays")
            result = DataDescribeCommand(lambda _: data).execute(
                self.dataset_id.get(), [self.column.get()]
            )
            view = present_summary(result[self.column.get()])
            lines = [f"{name}: {value:g}" for name, value in view.points]
            if self.research.get():
                lines.extend(f"{name}: {value}" for name, value in view.details)
            self.output.configure(text="\n".join(lines) or "No valid values")
            scale = max((abs(value) for _, value in view.points), default=0) or 1
            for index, (name, value) in enumerate(view.points):
                y = 15 + index * 45
                width = max(1, self.graph.winfo_width())
                zero = width * 0.55
                end = zero + (width * 0.4) * (value / scale)
                self.graph.create_rectangle(
                    min(zero, end), y, max(zero, end), y + 20, fill=theme.ACCENT
                )
                self.graph.create_text(
                    4, y + 10, text=name, anchor="w", fill=theme.TEXT
                )
        except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
            self.output.configure(text=str(exc))
