"""Tk view for exact paired signed-rank tests."""

import json
import tkinter as tk

from math_sim.application.signed_rank_history import SignedRankHistoryCommand
from math_sim.ui import theme


# {
#   責務: [SignedRankPage: 対応列の符号順位検定を表示する],
#   フィールド: [data: JSON入力, output: 結果表示],
# }
class SignedRankPage(tk.Frame):
    """Calculate a signed-rank test using the dataset command."""

    # {
    #   責務: [__init__: 検定の入力と結果表示を構築する],
    #   処理: [1: 入力欄と実行ボタンを配置する],
    #   引数: [parent: 親ウィジェット, command_factory: データから検定コマンドを作る関数],
    #   戻り値: [],
    # }
    def __init__(self, parent, command_factory):
        super().__init__(parent, bg=theme.BG)
        self._command_factory = command_factory
        self.dataset_id = tk.StringVar(value="local")
        self.first = tk.StringVar(value="after")
        self.second = tk.StringVar(value="before")
        self.alpha = tk.StringVar(value="0.05")
        self.alternative = tk.StringVar(value="two-sided")
        self.include_history = tk.BooleanVar(value=False)
        self.history_record = None
        tk.Label(self, text="Paired Signed-Rank Test", bg=theme.BG, fg=theme.TEXT).pack(
            anchor="w"
        )
        for label, variable in (
            ("Dataset ID", self.dataset_id),
            ("First column", self.first),
            ("Second column", self.second),
            ("Alpha", self.alpha),
        ):
            row = tk.Frame(self, bg=theme.BG)
            row.pack(fill="x")
            tk.Label(
                row, text=label, bg=theme.BG, fg=theme.TEXT, width=16, anchor="w"
            ).pack(side="left")
            tk.Entry(row, textvariable=variable).pack(side="left")
        tk.OptionMenu(self, self.alternative, "two-sided", "less", "greater").pack(
            anchor="w"
        )
        self.data = tk.Text(self, height=6)
        self.data.insert("1.0", '{"before": [10, 20, 30], "after": [12, 21, 34]}')
        self.data.pack(fill="x")
        tk.Checkbutton(
            self, text="Include history in result", variable=self.include_history
        ).pack(anchor="w")
        tk.Button(self, text="Run signed-rank test", command=self.run).pack(anchor="w")
        self.output = tk.Label(
            self, bg=theme.BG, fg=theme.TEXT, justify="left", wraplength=700
        )
        self.output.pack(anchor="w")

    # {
    #   責務: [run: 対応列を検定して結果を表示する],
    #   処理: [1: JSONを検証する, 2: コマンドを実行して結果かエラーを表示する],
    #   引数: [],
    #   戻り値: [],
    # }
    def run(self):
        """Calculate on request and replace the previous output."""
        self.history_record = None
        try:
            data = json.loads(self.data.get("1.0", "end"))
            if not isinstance(data, dict) or any(
                not isinstance(v, list) for v in data.values()
            ):
                raise ValueError("Expected an object of column arrays")
            command = self._command_factory(data)
            records = []
            if self.include_history.get():
                command = SignedRankHistoryCommand(command, records.append)
            result = command.execute(
                self.dataset_id.get(),
                self.first.get(),
                self.second.get(),
                alternative=self.alternative.get(),
                alpha=float(self.alpha.get()),
            )
            if records:
                self.history_record = records[0]
            test = result.test
            decision = "reject" if test.p_value <= test.alpha else "do not reject"
            history = (
                "\nHistory: " + json.dumps(self.history_record, allow_nan=False)
                if self.history_record is not None
                else ""
            )
            self.output.configure(
                text=(
                    f"{result.first} - {result.second}\n"
                    f"n={test.n}, zeros={test.zeros}, missing pairs={result.missing_count}\n"
                    f"Positive rank={test.positive_rank!r}, negative rank={test.negative_rank!r}\n"
                    f"Alternative={test.alternative}, alpha={test.alpha!r}, p={test.p_value!r}: {decision}\n"
                    "Assumes independent pairs and symmetric differences." + history
                )
            )
        except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as exc:
            self.output.configure(text=str(exc))
