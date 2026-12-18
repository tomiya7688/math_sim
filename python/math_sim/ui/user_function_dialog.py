from __future__ import annotations

import tkinter as tk
import threading
from queue import Empty, Queue
from tkinter import filedialog, messagebox, ttk

from math_sim.application.user_functions import UserFunctionService
from math_sim.user_functions.approval import ExecutionApproval
from math_sim.user_functions.contracts import FunctionSpec
from math_sim.user_functions.security import SecurityReport


# {
#   責務: [UserFunctionDialog: 関数の検査・確認・積分を画面から操作する],
#   フィールド: []
# }
class UserFunctionDialog(tk.Toplevel):
    # {
    #   責務: [__init__: 画面と操作状態を構築する],
    #   処理: [1: 画面の入力と操作を配置する],
    #   引数: [parent, service: 親画面と関数サービス],
    #   戻り値: []
    # }
    def __init__(self, parent: tk.Widget, service: UserFunctionService) -> None:
        super().__init__(parent)
        self.title("User function")
        self.transient(parent.winfo_toplevel())
        self._service = service
        self._approved: tuple[FunctionSpec, ExecutionApproval] | None = None
        self._results: Queue[tuple[bool, str]] = Queue()
        self._running = False
        self._generation = 0
        self._run_generation = 0
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.provider = tk.StringVar(value="python")
        self.path = tk.StringVar()
        self.entrypoint = tk.StringVar(value="evaluate")
        self.warnings = tk.BooleanVar(value=False)
        self.lower = tk.StringVar(value="0")
        self.upper = tk.StringVar(value="1")
        self.samples = tk.StringVar(value="10000")
        self.status = tk.StringVar(value="Inspect the file before approving execution.")
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)
        ttk.Label(
            frame,
            text="Static checks are not a sandbox. Code runs with your OS permissions.",
            wraplength=540,
        ).pack(anchor="w")
        ttk.Combobox(
            frame,
            textvariable=self.provider,
            values=("python", "cpp"),
            state="readonly",
        ).pack(fill="x")
        ttk.Entry(frame, textvariable=self.path, width=70).pack(fill="x")
        ttk.Button(frame, text="Browse…", command=self._browse).pack(anchor="w")
        ttk.Label(frame, text="Python entry point").pack(anchor="w")
        ttk.Entry(frame, textvariable=self.entrypoint).pack(fill="x")
        self.report = tk.Text(
            frame, height=10, width=70, state="disabled", takefocus=True
        )
        self.report.pack(fill="both", expand=True, pady=6)
        ttk.Button(frame, text="Inspect", command=self._inspect).pack(anchor="w")
        self.warning_control = ttk.Checkbutton(
            frame,
            text="I have reviewed the warnings",
            variable=self.warnings,
            state="disabled",
        )
        self.warning_control.pack(anchor="w")
        self.approve_button = ttk.Button(
            frame, text="Approve execution…", command=self._approve, state="disabled"
        )
        self.approve_button.pack(anchor="w")
        for label, variable in (
            ("Lower", self.lower),
            ("Upper", self.upper),
            ("Samples", self.samples),
        ):
            ttk.Label(frame, text=label).pack(anchor="w")
            ttk.Entry(frame, textvariable=variable).pack(fill="x")
        self.run = ttk.Button(
            frame, text="Integrate", command=self._integrate, state="disabled"
        )
        self.run.pack(anchor="w", pady=5)
        ttk.Label(frame, textvariable=self.status, wraplength=540).pack(anchor="w")
        for variable in (self.provider, self.path, self.entrypoint):
            variable.trace_add("write", self._invalidate)
        self.warnings.trace_add("write", self._invalidate_approval)

    # {
    #   責務: [_invalidate: 選択変更時に承認を取り消す],
    #   処理: [1: 検査と承認を無効にする],
    #   引数: [args: 変更通知],
    #   戻り値: []
    # }
    def _invalidate(self, *_args: object) -> None:
        self._generation += 1
        self._invalidate_approval()
        self.approve_button.configure(state="disabled")
        self.warning_control.configure(state="disabled")
        self.warnings.set(False)

    # {
    #   責務: [_invalidate_approval: 実行承認を無効にする],
    #   処理: [1: 実行ボタンと承認状態を更新する],
    #   引数: [args: 変更通知],
    #   戻り値: []
    # }
    def _invalidate_approval(self, *_args: object) -> None:
        self._approved = None
        self.run.configure(state="disabled")
        self.status.set("Inspect and approve the current selection.")

    # {
    #   責務: [_browse: 対象ファイルを選択する],
    #   処理: [1: 選択したパスを入力へ反映する],
    #   引数: [],
    #   戻り値: []
    # }
    def _browse(self) -> None:
        path = filedialog.askopenfilename(parent=self)
        if path:
            self.path.set(path)

    # {
    #   責務: [_spec: 現在の入力を関数仕様にする],
    #   処理: [1: 入力値を仕様にまとめる],
    #   引数: [],
    #   戻り値: [spec: 関数仕様]
    # }
    def _spec(self) -> FunctionSpec:
        return FunctionSpec(
            name="custom",
            provider=self.provider.get(),
            path=self.path.get(),
            entrypoint=self.entrypoint.get(),
        )

    # {
    #   責務: [_show_report: 検査結果を表示する],
    #   処理: [1: 実行権限と検査結果を画面に表示する],
    #   引数: [spec, report: 仕様と検査結果],
    #   戻り値: [text: 確認文]
    # }
    def _show_report(self, spec: FunctionSpec, report: SecurityReport) -> str:
        lines = [
            f"Provider: {spec.provider}",
            f"Path: {report.path}",
            f"SHA-256: {report.sha256}",
            f"Entry point: {spec.entrypoint if spec.provider == 'python' else 'executable'}",
            "Permission: execute as current OS user",
            "Static checks are not a sandbox.",
        ]
        lines.extend(
            f"{item.severity} [{item.code}] line {item.line or '-'}: {item.message}"
            for item in report.findings
        )
        if not report.findings:
            lines.append("No static findings.")
        text = "\n".join(lines)
        self.report.configure(state="normal")
        self.report.delete("1.0", "end")
        self.report.insert("1.0", text)
        self.report.configure(state="disabled")
        return text

    # {
    #   責務: [_inspect: 対象ファイルを検査する],
    #   処理: [1: 検査結果を表示して操作を更新する],
    #   引数: [],
    #   戻り値: []
    # }
    def _inspect(self) -> None:
        self._invalidate()
        try:
            spec = self._spec()
            report = self._service.inspect(spec)
            self._show_report(spec, report)
            if not report.critical and report.sha256:
                self.approve_button.configure(state="normal")
                if report.warnings:
                    self.warning_control.configure(state="normal")
            self.status.set("Review the findings before approving.")
        except (ValueError, OSError) as exc:
            self.status.set(str(exc))

    # {
    #   責務: [_confirm: 実行の明示確認を求める],
    #   処理: [1: 検査結果を表示して利用者の回答を得る],
    #   引数: [spec, report: 仕様と検査結果],
    #   戻り値: [confirmed: 利用者の回答]
    # }
    def _confirm(self, spec: FunctionSpec, report: SecurityReport) -> bool:
        details = self._show_report(spec, report)
        return messagebox.askyesno(
            "Approve user code execution",
            details + "\n\nTrust and execute this code?",
            parent=self,
            default="no",
        )

    # {
    #   責務: [_approve: 実行承認を取得する],
    #   処理: [1: 確認結果を取得して実行操作を更新する],
    #   引数: [],
    #   戻り値: []
    # }
    def _approve(self) -> None:
        if self._running:
            return
        self._invalidate_approval()
        try:
            self._approved = self._service.approve(
                self._spec(),
                warnings_acknowledged=self.warnings.get(),
                confirm=self._confirm,
            )
            self.run.configure(state="normal")
            self.status.set("Approved for this file and hash.")
        except (ValueError, OSError, PermissionError) as exc:
            self.status.set(str(exc))

    # {
    #   責務: [_integrate: 積分を開始する],
    #   処理: [1: 入力を読み取り処理を開始する],
    #   引数: [],
    #   戻り値: []
    # }
    def _integrate(self) -> None:
        if self._approved is None or self._running:
            return
        spec, approval = self._approved
        try:
            lower, upper, samples = (
                float(self.lower.get()),
                float(self.upper.get()),
                int(self.samples.get()),
            )
        except ValueError as exc:
            self.status.set(str(exc))
            return
        self._running = True
        self._run_generation = self._generation
        self.run.configure(state="disabled")
        self.status.set("Integrating…")
        threading.Thread(
            target=self._integrate_worker,
            args=(spec, approval, lower, upper, samples),
            daemon=True,
        ).start()
        self.after(100, self._poll)

    # {
    #   責務: [_integrate_worker: バックグラウンドで積分する],
    #   処理: [1: 結果または失敗をキューへ送る],
    #   引数: [spec, approval, lower, upper, samples: 積分条件と承認],
    #   戻り値: []
    # }
    def _integrate_worker(
        self,
        spec: FunctionSpec,
        approval: ExecutionApproval,
        lower: float,
        upper: float,
        samples: int,
    ) -> None:
        try:
            result = self._service.integrate(
                spec, approval, lower, upper, samples, None
            )
            self._results.put(
                (
                    True,
                    f"Estimate {result.estimate:.10g}, standard error {result.standard_error:.6g}",
                )
            )
        except Exception as exc:
            self._results.put((False, f"User function failed ({type(exc).__name__})."))

    # {
    #   責務: [_poll: 積分結果を画面へ反映する],
    #   処理: [1: 結果キューを確認して表示する],
    #   引数: [],
    #   戻り値: []
    # }
    def _poll(self) -> None:
        try:
            success, message = self._results.get_nowait()
        except Empty:
            self.after(100, self._poll)
            return
        self._running = False
        if self._run_generation != self._generation:
            self.status.set(
                "Previous selection finished. Inspect the current selection."
            )
            return
        if not success:
            self._invalidate()
        elif self._approved is not None:
            self.run.configure(state="normal")
        self.status.set(message)

    # {
    #   責務: [ _close: 実行中の画面終了を防ぐ],
    #   処理: [1: 実行状態を確認して画面を閉じる],
    #   引数: [],
    #   戻り値: []
    # }
    def _close(self) -> None:
        if self._running:
            self.status.set(
                "Wait for the current integration to finish before closing."
            )
            return
        self.destroy()
