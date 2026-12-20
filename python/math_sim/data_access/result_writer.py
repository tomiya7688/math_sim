"""Write an explicitly approved result to a scoped local file."""

from pathlib import Path

from .export import ExportMetadata, authorize_external_export
from .scope import DatasetScope


# {
#   責務: [write_shared_result: 承認済み結果を許可範囲に新規保存する],
#   処理: [1: 承認とパスを検証する, 2: 新規ファイルへ保存する],
#   引数: [scope: 書込許可範囲, path: 保存先, content: 出力本文, metadata: 機密分類, user_confirmed: 明示承認],
#   戻り値: [警告のタプル]
# }
def write_shared_result(
    scope: DatasetScope,
    path: Path,
    content: str,
    metadata: ExportMetadata,
    *,
    user_confirmed: bool = False,
) -> tuple[str, ...]:
    """Write a new UTF-8 file after consent; existing files are never overwritten."""
    warnings = authorize_external_export(metadata, user_confirmed=user_confirmed)
    destination = scope.authorize(path, write=True)
    with destination.open("x", encoding="utf-8", newline="") as output:
        output.write(content)
    return warnings
