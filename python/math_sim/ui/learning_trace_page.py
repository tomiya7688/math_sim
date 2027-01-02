"""Tk view for stepping through the trace of a preset learning exercise."""

import json
import tkinter as tk

from math_sim.application.learning_trace import LearningTraceCommand
from math_sim.learning.expression import format_expression
from math_sim.learning.plan import (
    RuleRequest,
    applicable_steps,
    available_rules,
    shortest_plan,
)
from math_sim.ui import theme

_MAX_RULES = 64
_PLAY_INTERVAL_MS = 1200


# {
#   責務: [_parse_path_text: 入力された位置の文字列を添字列へ変える],
#   処理: [1: 空欄なら根を指す空列を返す, 2: カンマで区切って検査する, 3: 整数の列にする],
#   引数: [text: 例 "0, 1" の位置指定],
#   戻り値: [添字列],
#   エラー: [整数でない項目があればValueError]
# }
def _parse_path_text(text) -> tuple[int, ...]:
    if not isinstance(text, str):
        raise TypeError("path must be text")
    stripped = text.strip()
    if not stripped:
        return ()
    parts = [part.strip() for part in stripped.split(",")]
    if any(not (part.isascii() and part.isdigit()) for part in parts):
        raise ValueError("path must contain nonnegative integers")
    return tuple(int(part) for part in parts)


# {
#   責務: [_requests_json: 規則要求の列を入力欄の JSON 配列へ変える],
#   処理: [1: 規則 ID と位置を取り出す, 2: JSON 文字列にする],
#   引数: [requests: 規則要求の列],
#   戻り値: [JSON 配列の文字列]
# }
def _requests_json(requests) -> str:
    return json.dumps(
        [
            {"rule_id": request.rule_id, "path": list(request.path)}
            for request in requests
        ],
        ensure_ascii=False,
    )


# {
#   責務: [_load_rules_json: 入力欄の文字列を規則の配列として読む],
#   処理: [1: JSON を解釈する, 2: 配列であることを確認する],
#   引数: [text: 入力欄の文字列],
#   戻り値: [項目の配列],
#   エラー: [JSON として不正、または配列でなければValueError]
# }
def _load_rules_json(text):
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError("rules must be a JSON array") from exc
    if not isinstance(data, list):
        raise ValueError("rules must be a JSON array")
    return data


# {
#   責務: [LearningTracePage: 固定課題の途中式を1ステップずつ表示する],
#   フィールド: [result: 実行結果, step_index: 表示中のステップ位置, play_job: 自動再生の予約]
# }
class LearningTracePage(tk.Frame):
    """Run a preset exercise and step through its recorded transformations."""

    # {
    #   責務: [__init__: 課題選択・規則入力・ステップ操作を構築する],
    #   処理: [1: 課題と規則の入力欄を置く, 2: 実行とステップ操作のボタンを置く, 3: 表示欄を用意する],
    #   引数: [parent: 親ウィジェット, command_factory: 実行コマンドを作る関数],
    #   戻り値: []
    # }
    def __init__(self, parent, command_factory=LearningTraceCommand):
        super().__init__(parent, bg=theme.BG)
        self._command_factory = command_factory
        self.exercise = tk.StringVar(value="addition")
        self.result = None
        self.step_index = 0
        self.play_job = None

        names = tuple(command_factory().exercise_names())
        if names:
            self.exercise.set(names[0])
        tk.Label(self, text="Learning Trace", bg=theme.BG, fg=theme.TEXT).pack(
            anchor="w"
        )
        tk.OptionMenu(self, self.exercise, *(names or ("addition",))).pack(anchor="w")
        self.target = tk.Label(
            self, text="Target: -", bg=theme.BG, fg=theme.TEXT, justify="left"
        )
        self.target.pack(anchor="w")
        builder = tk.Frame(self, bg=theme.BG)
        builder.pack(anchor="w")
        rule_ids = tuple(available_rules())
        self.rule_choice = tk.StringVar(value=rule_ids[0] if rule_ids else "")
        tk.OptionMenu(builder, self.rule_choice, *(rule_ids or ("",))).pack(side="left")
        self.path_text = tk.Entry(builder, width=8)
        self.path_text.pack(side="left")
        tk.Button(builder, text="Add step", command=self.add_step).pack(side="left")
        tk.Button(builder, text="Remove last", command=self.remove_last_step).pack(
            side="left"
        )
        self.rules = tk.Text(self, height=6)
        self.rules.pack(fill="x")
        self.exercise.trace_add("write", self._fill_default_rules)

        buttons = tk.Frame(self, bg=theme.BG)
        buttons.pack(anchor="w")
        for label, command in (
            ("Run exercise", self.run),
            ("First step", self.show_first),
            ("Previous step", self.show_previous),
            ("Next step", self.show_next),
            ("Play", self.start_play),
            ("Stop", self.stop_play),
            ("Suggest steps", self.suggest_steps),
            ("Solve", self.solve_exercise),
        ):
            tk.Button(buttons, text=label, command=command).pack(side="left")

        self.hints = tk.Frame(self, bg=theme.BG)
        self.hints.pack(anchor="w")

        self.output = tk.Label(
            self, bg=theme.BG, fg=theme.TEXT, justify="left", wraplength=700
        )
        self.output.pack(anchor="w")
        self._fill_default_rules()
        self.rules.edit_modified(False)
        self.rules.bind("<<Modified>>", self._rules_modified)

    # {
    #   責務: [_fill_default_rules: 選択中の課題の目標式と既定の規則列を画面へ入れる],
    #   処理: [1: 以前の結果を破棄する, 2: 課題の目標式と既定の規則列を得る, 3: 目標式と入力欄を更新する],
    #   引数: [event: 課題選択の変更通知（未使用）],
    #   戻り値: []
    # }
    def _fill_default_rules(self, *_event):
        self._invalidate_result()
        command = self._command_factory()
        try:
            requests = command.default_requests(self.exercise.get())
            target = command.expected_expressions(self.exercise.get())[1]
        except (ValueError, TypeError):
            return
        self.target.configure(text=f"Target: {format_expression(target)}")
        self.rules.delete("1.0", "end")
        self.rules.insert("1.0", _requests_json(requests))

    # {
    #   責務: [_invalidate_result: 入力変更時に以前の実行結果と候補を破棄する],
    #   処理: [1: 自動再生を止める, 2: 結果と表示位置を初期化する, 3: 古い表示と候補を消す],
    #   引数: [],
    #   戻り値: []
    # }
    def _invalidate_result(self):
        self.stop_play()
        self.result = None
        self.step_index = 0
        self.output.configure(text="")
        self._clear_hints()

    # {
    #   責務: [_clear_hints: 表示中の候補行をすべて取り除く],
    #   処理: [1: 候補欄の子を取り除く],
    #   引数: [],
    #   戻り値: []
    # }
    def _clear_hints(self):
        for child in self.hints.winfo_children():
            child.destroy()

    # {
    #   責務: [_rules_modified: 規則入力の変更を検知する],
    #   処理: [1: 変更フラグを確認して解除する, 2: 実行結果を破棄する],
    #   引数: [event: Tk の変更通知],
    #   戻り値: []
    # }
    def _rules_modified(self, _event):
        if self.rules.edit_modified():
            self.rules.edit_modified(False)
            self._invalidate_result()

    # {
    #   責務: [suggest_steps: 表示中の式に適用できる規則を押せる行として並べる],
    #   処理: [1: 以前の候補を消す, 2: 適用できる規則を集める, 3: 理由または押せる行を並べる],
    #   引数: [],
    #   戻り値: []
    # }
    def suggest_steps(self):
        """Show the applicable rules as rows that append the step when pressed."""
        self._clear_hints()
        try:
            actions = self.hint_actions()
        except (ValueError, TypeError, RecursionError) as exc:
            self._show_hint_message(str(exc))
            return
        if not actions:
            self._show_hint_message("No rule can be applied")
            return
        for label, hint in actions:
            tk.Button(
                self.hints,
                text=label,
                command=lambda hint=hint: self.add_hint_step(hint),
            ).pack(anchor="w")

    # {
    #   責務: [_show_hint_message: 候補の代わりに理由を1行で出す],
    #   処理: [1: 表示用のラベルを置く],
    #   引数: [message: 表示する文],
    #   戻り値: []
    # }
    def _show_hint_message(self, message):
        tk.Label(self.hints, text=message, bg=theme.BG, fg=theme.TEXT).pack(anchor="w")

    # {
    #   責務: [solve_exercise: 課題の開始式から目標式までの最短の規則列を入力欄へ入れる],
    #   処理: [1: 開始式と目標式を得る, 2: 最短の規則列を探す, 3: 結果に応じて入力欄か理由を表示する],
    #   引数: [],
    #   戻り値: []
    # }
    def solve_exercise(self):
        """Fill the rules box with a shortest plan for the selected exercise."""
        try:
            source, target = self._command_factory().expected_expressions(
                self.exercise.get()
            )
            plan = shortest_plan(source, target)
        except (ValueError, TypeError, RecursionError) as exc:
            self.output.configure(text=str(exc))
            return
        if plan is None:
            self.output.configure(text="No plan was found within the search limits")
            return
        if not plan:
            self.output.configure(text="The exercise already starts at its target")
            return
        self._write_requests(plan)

    # {
    #   責務: [hint_actions: 表示中の式に対する候補の表示名と要求を返す],
    #   処理: [1: 対象の式を決める, 2: 適用できる規則を表示名付きで並べる],
    #   引数: [],
    #   戻り値: [表示名と規則要求の組の列],
    #   エラー: [課題が不明ならValueError]
    # }
    def hint_actions(self):
        return tuple(
            (f"{hint.rule_id} at path {list(hint.path)}", hint)
            for hint in applicable_steps(self._hint_expression())
        )

    # {
    #   責務: [add_hint_step: 候補の規則要求を最後のステップとして追加する],
    #   処理: [1: 現在の規則列を読む, 2: 上限を確認する, 3: 入力欄を更新する],
    #   引数: [hint: 追加する規則要求],
    #   戻り値: []
    # }
    def add_hint_step(self, hint):
        """Append a suggested rule request to the submitted steps."""
        try:
            requests = self._current_requests()
            if len(requests) >= _MAX_RULES:
                raise ValueError("Expected between 1 and 64 rules")
        except (ValueError, TypeError) as exc:
            self.output.configure(text=str(exc))
            return
        self._write_requests(requests + (hint,))

    # {
    #   責務: [_hint_expression: ヒントの対象にする現在の式を決める],
    #   処理: [1: 実行結果があれば表示中のステップの出力を使う, 2: 無ければ課題の開始式を使う],
    #   引数: [],
    #   戻り値: [対象の式],
    #   エラー: [課題が不明ならValueError]
    # }
    def _hint_expression(self):
        if self.result is not None and self.result.trace.steps:
            steps = self.result.trace.steps
            index = max(0, min(self.step_index, len(steps) - 1))
            return steps[index].output_expr
        return self._command_factory().expected_expressions(self.exercise.get())[0]

    # {
    #   責務: [add_step: 選択した規則と位置を最後のステップとして追加する],
    #   処理: [1: 位置の入力と現在の規則列を検査する, 2: 上限を確認する, 3: 入力欄を更新する],
    #   引数: [],
    #   戻り値: []
    # }
    def add_step(self):
        """Append the selected rule and path to the submitted steps."""
        try:
            path = _parse_path_text(self.path_text.get())
            requests = self._current_requests()
            if len(requests) >= _MAX_RULES:
                raise ValueError("Expected between 1 and 64 rules")
        except (ValueError, TypeError) as exc:
            self.output.configure(text=str(exc))
            return
        self._write_requests(requests + (RuleRequest(self.rule_choice.get(), path),))

    # {
    #   責務: [remove_last_step: 最後のステップを取り除く],
    #   処理: [1: 現在の規則列を読む, 2: 空なら理由を表示して終える, 3: 最後を取り除いて書き出す],
    #   引数: [],
    #   戻り値: []
    # }
    def remove_last_step(self):
        """Remove the last submitted step, keeping the rest."""
        try:
            requests = self._current_requests()
        except (ValueError, TypeError) as exc:
            self.output.configure(text=str(exc))
            return
        if not requests:
            self.output.configure(text="There are no steps to remove")
            return
        self._write_requests(requests[:-1])

    # {
    #   責務: [_current_requests: 入力欄の内容を規則要求の列として読む],
    #   処理: [1: 空欄なら段なしとして扱う, 2: JSON を解釈する],
    #   引数: [],
    #   戻り値: [規則要求の列],
    #   エラー: [JSON や項目が不正ならValueError]
    # }
    def _current_requests(self):
        text = self.rules.get("1.0", "end")
        if isinstance(text, str) and not text.strip():
            return ()
        data = _load_rules_json(text)
        if len(data) > _MAX_RULES:
            raise ValueError("Expected between 1 and 64 rules")
        return tuple(self._entry_request(entry) for entry in data)

    # {
    #   責務: [_write_requests: 規則列を入力欄へ書き戻し、以前の結果を破棄する],
    #   処理: [1: 入力欄を置き換える, 2: 実行結果を破棄する],
    #   引数: [requests: 書き戻す規則要求の列],
    #   戻り値: []
    # }
    def _write_requests(self, requests):
        self.rules.delete("1.0", "end")
        self.rules.insert("1.0", _requests_json(requests))
        self._invalidate_result()

    # {
    #   責務: [run: 入力された規則列を実行して最初のステップを表示する],
    #   処理: [1: 古い結果を破棄する, 2: 規則列を解釈する, 3: 実行結果の先頭を表示する],
    #   引数: [],
    #   戻り値: []
    # }
    def run(self):
        """Execute the submitted rules and show the first recorded step."""
        self._invalidate_result()
        self.rules.edit_modified(False)
        try:
            requests = self._parse_requests()
            self.result = self._command_factory().execute(self.exercise.get(), requests)
        except (ValueError, TypeError, KeyError, RecursionError) as exc:
            self.output.configure(text=str(exc))
            return
        self._show_step(0)

    # {
    #   責務: [show_first: 先頭のステップを表示する],
    #   処理: [1: 自動再生を止める, 2: 位置を先頭へ戻して表示する],
    #   引数: [],
    #   戻り値: []
    # }
    def show_first(self):
        """Show the first recorded step."""
        self.stop_play()
        self._show_step(0)

    # {
    #   責務: [start_play: 一定間隔で次のステップへ進める],
    #   処理: [1: 実行前や空のトレースは理由を表示して終える, 2: 末尾なら先頭へ戻す, 3: 次の表示を予約する],
    #   引数: [],
    #   戻り値: []
    # }
    def start_play(self):
        """Advance one step per interval until the last step or a stop request."""
        self.stop_play()
        if self.result is None:
            self.output.configure(text="Run an exercise first")
            return
        if not self.result.trace.steps:
            self.output.configure(text="No calculation steps were recorded")
            return
        if self.step_index >= len(self.result.trace.steps) - 1:
            # 末尾から再生したときは先頭へ戻して続ける
            self._show_step(0)
        self.play_job = self.after(_PLAY_INTERVAL_MS, self._advance_play)

    # {
    #   責務: [stop_play: 予約済みの自動再生を止める],
    #   処理: [1: 予約があれば取り消す, 2: 予約を空にする],
    #   引数: [],
    #   戻り値: []
    # }
    def stop_play(self):
        """Cancel a pending automatic step without touching the display."""
        if self.play_job is not None:
            self.after_cancel(self.play_job)
            self.play_job = None

    # {
    #   責務: [_advance_play: 予約した自動再生の1回分を実行する],
    #   処理: [1: 予約を空にする, 2: 次のステップを表示する, 3: 末尾まで残っていれば次を予約する],
    #   引数: [],
    #   戻り値: []
    # }
    def _advance_play(self):
        self.play_job = None
        if self.result is None:
            return
        steps = self.result.trace.steps
        if self.step_index >= len(steps) - 1:
            return
        self._show_step(self.step_index + 1)
        if self.result is not None and self.step_index < len(steps) - 1:
            self.play_job = self.after(_PLAY_INTERVAL_MS, self._advance_play)

    # {
    #   責務: [show_previous: 1つ前のステップを表示する],
    #   処理: [1: 自動再生を止める, 2: 現在位置を1つ戻して表示する],
    #   引数: [],
    #   戻り値: []
    # }
    def show_previous(self):
        """Show the step before the current one."""
        self.stop_play()
        self._show_step(self.step_index - 1)

    # {
    #   責務: [show_next: 1つ後のステップを表示する],
    #   処理: [1: 自動再生を止める, 2: 現在位置を1つ進めて表示する],
    #   引数: [],
    #   戻り値: []
    # }
    def show_next(self):
        """Show the step after the current one."""
        self.stop_play()
        self._show_step(self.step_index + 1)

    # {
    #   責務: [_parse_requests: 規則の JSON 配列を適用要求へ変換する],
    #   処理: [1: 入力が空なら課題の既定の規則列を使う, 2: JSON を解釈する, 3: 各要素の形を検査する],
    #   引数: [],
    #   戻り値: [規則要求の列],
    #   エラー: [要素数や項目が不正ならValueError]
    # }
    def _parse_requests(self):
        text = self.rules.get("1.0", "end")
        if isinstance(text, str) and not text.strip():
            # 空欄は選択中の課題の既定の規則列として扱う
            return self._command_factory().default_requests(self.exercise.get())
        data = _load_rules_json(text)
        if not 1 <= len(data) <= _MAX_RULES:
            raise ValueError("Expected between 1 and 64 rules")
        return tuple(self._entry_request(entry) for entry in data)

    # {
    #   責務: [_entry_request: 1つの入力項目を規則要求へ変換する],
    #   処理: [1: 項目の形と位置の型を検査する, 2: 規則要求を作る],
    #   引数: [entry: rule_id と path を持つ辞書],
    #   戻り値: [規則要求],
    #   エラー: [項目や位置が不正ならValueError]
    # }
    @staticmethod
    def _entry_request(entry):
        if not isinstance(entry, dict) or set(entry) != {"rule_id", "path"}:
            raise ValueError("Expected rule_id and path")
        path = entry["path"]
        if (
            not isinstance(path, list)
            or len(path) > _MAX_RULES
            or any(type(index) is not int or index < 0 for index in path)
        ):
            raise ValueError("Expected a path of at most 64 indices")
        return RuleRequest(entry["rule_id"], tuple(path))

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
