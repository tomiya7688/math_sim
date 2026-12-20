"""Explicit consent checks for sharing dataset-derived results."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ExportMetadata:
    """Classification supplied by the producing operation."""

    contains_sensitive_data: bool
    anonymized: bool
    minimum_group_size: int | None = None

    def __post_init__(self) -> None:
        if self.minimum_group_size is not None and self.minimum_group_size < 1:
            raise ValueError("Group size must be positive")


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
