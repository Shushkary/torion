from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class StagedObservation:
    staging_id: str
    source_file: str
    source_line: str
    fields: dict[str, Any]
    status: str = "UNVERIFIED"
    verified_by: str | None = None

    def __post_init__(self) -> None:
        if (
            not self.staging_id.strip()
            or not self.source_file.strip()
            or not self.source_line.strip()
        ):
            raise ValueError("staging identity is required")
        if self.status not in ("UNVERIFIED", "VERIFIED"):
            raise ValueError("invalid staging status")
        if self.status == "VERIFIED" and not self.verified_by:
            raise ValueError("verified_by is required for verified staging")

    def as_dict(self) -> dict[str, Any]:
        return {
            "staging_id": self.staging_id,
            "source_file": self.source_file,
            "source_line": self.source_line,
            "fields": self.fields,
            "status": self.status,
            "verified_by": self.verified_by,
        }
