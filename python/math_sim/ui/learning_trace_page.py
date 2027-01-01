"""Tk view for stepping through the trace of a preset learning exercise."""

import json
import tkinter as tk

from math_sim.application.learning_trace import LearningTraceCommand
from math_sim.learning.expression import format_expression
from math_sim.learning.plan import RuleRequest
from math_sim.ui import theme

_MAX_RULES = 64
_DEFAULT_RULES = '[{"rule_id": "arithmetic.add_constants", "path": []}]'


# {
#   責務: [LearningTracePage: 固定課題の途中式を1ステップずつ表示する],
#   フィールド: [result: 実行結果, step_index: 表示中のステップ位置]
# }
class LearningTracePage(tk.Frame):
    """Run a preset exercise and step through its recorded transformations."""

    # {
    #   責務: [__init__: 課題選択・規則入力・ステップ操作を構築する],
    #   処理: [1: 課題と規則の入力欄を置く, 2: 実行と前後移動のボタンを置く, 3: 表示欄を用意する],
    #   引数: [parent: 親ウィジェット, command_factory: 実行コマンドを作る関数],
    #   戻り値: []
    # }
    def __init__(self, parent, command_factory=LearningTraceCommand):
        super().__init__(parent, bg=theme.BG)
        self._command_factory = command_factory
        self.exercise = tk.StringVar(value="addition")
        self.result = None
        self.step_index = 0

        names = tuple(command_factory().exercise_names())
        if names:
            self.exercise.set(names[0])
        tk.Label(self, text="Learning Trace", bg=theme.BG, fg=theme.TEXT).pack(
            anchor="w"
        )
        tk.OptionMenu(self, self.exercise, *(names or ("addition",))).pack(anchor="w")
        self.rules = tk.Text(self, height=6)
        self.rules.insert("1.0", _DEFAULT_RULES)
        self.rules.pack(fill="x")

        buttons = tk.Frame(self, bg=theme.BG)
        buttons.pack(anchor="w")
        for label, command in (
            ("Run exercise", self.run),
            ("Previous step", self.show_previous),
            ("Next step", self.show_next),
        ):
            tk.Button(buttons, text=label, command=command).pack(side="left")

        self.output = tk.Label(
            self, bg=theme.BG, fg=theme.TEXT, justify="left", wraplength=700
        )
        self.output.pack(anchor="w")

    # {
    #   責務: [run: 入力された規則列を実行して最初のステップを表示する],
    #   処理: [1: 古い結果を破棄する, 2: 規則列を解釈する, 3: 実行結果の先頭を表示する],
    #   引数: [],
    #   戻り値: []
    # }
    def run(self):
        """Execute the submitted rules and show the first recorded step."""
        self.result = None
        self.step_index = 0
        try:
            requests = self._parse_requests()
            self.result = self._command_factory().execute(self.exercise.get(), requests)
        except (ValueError, TypeError, KeyError, RecursionError) as exc:
            self.output.configure(text=str(exc))
            return
        self._show_step(0)

    # {
    #   責務: [show_previous: 1つ前のステップを表示する],
    #   処理: [1: 現在位置を1つ戻して表示する],
    #   引数: [],
    #   戻り値: []
    # }
    def show_previous(self):
        """Show the step before the current one."""
        self._show_step(self.step_index - 1)

    # {
    #   責務: [show_next: 1つ後のステップを表示する],
    #   処理: [1: 現在位置を1つ進めて表示する],
    #   引数: [],
    #   戻り値: []
    # }
    def show_next(self):
        """Show the step after the current one."""
        self._show_step(self.step_index + 1)

    # {
    #   責務: [_parse_requests: 規則の JSON 配列を適用要求へ変換する],
    #   処理: [1: JSON を解釈する, 2: 各要素の形を検査する, 3: 規則要求の列を作る],
    #   引数: [],
    #   戻り値: [規則要求の列],
    #   エラー: [要素数や項目が不正ならValueError]
    # }
    def _parse_requests(self):
        data = json.loads(self.rules.get("1.0", "end"))
        if not isinstance(data, list) or not 1 <= len(data) <= _MAX_RULES:
            raise ValueError("Expected between 1 and 64 rules")
        requests = []
        for entry in data:
            if not isinstance(entry, dict) or set(entry) != {"rule_id", "path"}:
                raise ValueError("Expected rule_id and path")
            path = entry["path"]
            if not isinstance(path, list) or len(path) > _MAX_RULES:
                raise ValueError("Expected a path of at most 64 indices")
            requests.append(RuleRequest(entry["rule_id"], tuple(path)))
        return tuple(requests)

    # {
    #   責務: [_show_step: 指定位置のステップと照合結果を表示する],
    #   処理: [1: 位置を範囲内に丸める, 2: 変形前後の式と条件を並べる, 3: 課題との照合結果を添える],
    #   引数: [index: 表示したいステップ位置],
    #   戻り値: []
    # }
    def _show_step(self, index):
        if self.result is None:
            self.output.configure(text="Run an exercise first")
            return
        steps = self.result.trace.steps
        if not steps:
            # 空のトレースは契約上作れないが、表示側は例外にせず状態を伝える
            self.output.configure(text="No calculation steps were recorded")
            return
        index = max(0, min(index, len(steps) - 1))
        self.step_index = index
        step = steps[index]
        assessment = self.result.assessment
        conditions = ", ".join(step.conditions) if step.conditions else "none"
        open_conditions = (
            ", ".join(assessment.conditions) if assessment.conditions else "none"
        )
        self.output.configure(
            text=(
                f"Step {index + 1}/{len(steps)}: {step.rule_id} "
                f"at path {list(step.expression_path)}\n"
                f"{format_expression(step.input_expr)} -> "
                f"{format_expression(step.output_expr)}\n"
                f"Conditions: {conditions}\n"
                f"Verification: {step.verification.value}\n"
                f"{step.explanation}\n"
                f"Assessment: {assessment.status.value}, "
                f"open conditions: {open_conditions}\n"
                f"{assessment.message}"
            )
        )
