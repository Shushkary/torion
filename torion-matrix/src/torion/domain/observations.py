from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Any


@dataclass(frozen=True)
class Observation:
    id: str
    analyte: str
    matrix: str
    form: str
    property: str
    unit: str
    value: str | None
    method_status: str
    provenance: str
    reference_lo: str | None
    reference_hi: str | None
    reference_policy: str
    comparator: str
    observed_at: str
    revision: int
    verified: bool
    quality_ok: bool
    source_line: str

    def __post_init__(self) -> None:
        required = {
            "id": self.id,
            "analyte": self.analyte,
            "matrix": self.matrix,
            "form": self.form,
            "property": self.property,
            "unit": self.unit,
            "method_status": self.method_status,
            "provenance": self.provenance,
            "observed_at": self.observed_at,
            "source_line": self.source_line,
        }
        if any(
            not isinstance(value, str) or not value.strip()
            for value in required.values()
        ):
            raise ValueError("required observation field missing")
        if self.value is not None:
            number = Decimal(self.value)
            if not number.is_finite():
                raise ValueError("observation value must be finite")
        if self.revision < 1:
            raise ValueError("revision must be positive")
        if self.comparator not in ("=", "<", ">"):
            raise ValueError("invalid comparator")

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)
