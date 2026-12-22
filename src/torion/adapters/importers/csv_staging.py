import csv
import hashlib
from pathlib import Path
from typing import Any

from torion.adapters.storage.json_store import JsonObservationStore
from torion.domain.staging import StagedObservation

REQUIRED_COLUMNS = {
    "analyte",
    "matrix",
    "form",
    "unit",
    "value",
    "reference_lo",
    "reference_hi",
    "reference_policy",
    "comparator",
    "observed_at",
}


def _bool(value: str, *, field: str) -> bool:
    normalized = value.strip().lower()
    if normalized in ("true", "1", "yes"):
        return True
    if normalized in ("false", "0", "no"):
        return False
    raise ValueError(f"{field} must be true or false")


def _staging_id(source_name: str, line: int, row: dict[str, str]) -> str:
    material = source_name + ":" + str(line) + ":" + repr(sorted(row.items()))
    digest = hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]
    return "csv-" + digest


def stage_csv(path: str | Path, store: JsonObservationStore) -> int:
    source = Path(path)
    if not source.exists():
        raise ValueError("CSV source not found")
    with source.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = set(reader.fieldnames or ())
        missing = REQUIRED_COLUMNS - columns
        if missing:
            raise ValueError("CSV missing columns: " + ", ".join(sorted(missing)))
        current = store.load_staging()
        existing_ids = {item.staging_id for item in current}
        imported: list[StagedObservation] = []
        for row in reader:
            normalized: dict[str, Any] = {
                key: (value.strip() if value is not None else None)
                for key, value in row.items()
                if key is not None
            }
            if not normalized.get("analyte") or not normalized.get("matrix"):
                raise ValueError(
                    f"CSV line {reader.line_num}: analyte and matrix are required"
                )
            normalized["property"] = normalized.get("property") or "concentration"
            normalized["revision"] = int(normalized.get("revision") or "1")
            normalized["quality_ok"] = _bool(
                normalized.get("quality_ok") or "true",
                field=f"line {reader.line_num} quality_ok",
            )
            staging_id = _staging_id(source.name, reader.line_num, normalized)
            if staging_id in existing_ids:
                raise ValueError(
                    f"CSV line {reader.line_num}: staging record already exists"
                )
            imported.append(
                StagedObservation(
                    staging_id=staging_id,
                    source_file=source.name,
                    source_line=str(reader.line_num),
                    fields=normalized,
                )
            )
            existing_ids.add(staging_id)
    store.save_state(store.load(), [*current, *imported])
    return len(imported)
