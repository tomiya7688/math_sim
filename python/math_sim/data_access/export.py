"""Explicit consent checks for sharing dataset-derived results."""

from dataclasses import dataclass


# {
#   責務: [ExportMetadata: 出力の機密分類を保持する],
#   フィールド: [contains_sensitive_data: 機密情報の有無, anonymized: 匿名化状態, minimum_group_size: 最小群人数]
# }
@dataclass(frozen=True)
class ExportMetadata:
    """Classification supplied by the producing operation."""

    contains_sensitive_data: bool
    anonymized: bool
    minimum_group_size: int | None = None

    # {
    #   責務: [__post_init__: 群人数を検証する],
    #   処理: [1: 指定された人数が正であることを確認する],
    #   引数: [なし],
    #   戻り値: [なし]
    # }
    def __post_init__(self) -> None:
        if self.minimum_group_size is not None and self.minimum_group_size < 1:
            raise ValueError("Group size must be positive")


# {
#   責務: [authorize_external_export: 外部共有の承認と警告を検証する],
#   処理: [1: 明示承認を確認する, 2: 機密情報と少人数群の警告を返す],
#   引数: [metadata: 出力分類, user_confirmed: ユーザーの明示承認],
#   戻り値: [警告メッセージのタプル]
# }
def authorize_external_export(
    metadata: ExportMetadata, *, user_confirmed: bool = False
) -> tuple[str, ...]:
    """Require explicit consent and return disclosure warnings."""
    if user_confirmed is not True:
        raise PermissionError("External export requires explicit confirmation")
    warnings = []
    if metadata.contains_sensitive_data and not metadata.anonymized:
        warnings.append("Export contains sensitive data")
    if metadata.minimum_group_size is not None and metadata.minimum_group_size < 5:
        warnings.append("Small groups may identify individuals")
    return tuple(warnings)
