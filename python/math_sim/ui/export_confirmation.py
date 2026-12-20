"""Confirmation for sharing dataset-derived results."""

import tkinter as tk
from tkinter import messagebox

from math_sim.data_access.export import ExportMetadata, authorize_external_export


# {
#   責務: [confirm_external_export: 外部出力の注意を表示して明示的な承認を得る],
#   処理: [1: 分類と警告を表示する, 2: 明示承認を取得する],
#   引数: [parent, metadata: 親画面と出力分類],
#   戻り値: [承認された場合のみ True]
# }
def confirm_external_export(parent: tk.Misc, metadata: ExportMetadata) -> bool:
    """Ask for confirmation before sharing a result."""
    warnings = authorize_external_export(metadata, user_confirmed=True)
    details = [
        f"Contains sensitive data: {'yes' if metadata.contains_sensitive_data else 'no'}",
        f"Anonymized: {'yes' if metadata.anonymized else 'no'}",
    ]
    if metadata.minimum_group_size is not None:
        details.append(f"Minimum group size: {metadata.minimum_group_size}")
    details.extend(warnings)
    return messagebox.askyesno(
        "Confirm external export",
        "\n".join(details) + "\n\nShare this result externally?",
        parent=parent,
        icon=messagebox.WARNING,
        default=messagebox.NO,
    )
