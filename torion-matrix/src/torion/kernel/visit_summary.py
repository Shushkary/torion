"""Deterministic, non-clinical summary for a visit to a human clinician."""

from __future__ import annotations

from datetime import date
from typing import Any, Iterable

from torion.domain.observations import Observation


def build_visit_summary(
    observations: Iterable[Observation],
    from_date: str | None = None,
    to_date: str | None = None,
) -> dict[str, Any]:
    """Return facts only; no interpretation, diagnosis, or treatment advice."""
    _validate_date(from_date)
    _validate_date(to_date)
    if from_date and to_date and from_date > to_date:
        raise ValueError("from_date must not be later than to_date")

    verified = [item for item in observations if item.verified]
    facts = []
    for item in verified:
        if from_date and item.observed_at < from_date:
            continue
        if to_date and item.observed_at > to_date:
            continue
        facts.append(
            {
                "id": item.id,
                "analyte": item.analyte,
                "matrix": item.matrix,
                "form": item.form,
                "property": item.property,
                "value": str(item.value),
                "unit": item.unit,
                "method_status": item.method_status,
                "observed_at": item.observed_at,
                "revision": item.revision,
                "source_line": item.source_line,
            }
        )
    facts.sort(key=lambda row: (row["observed_at"], row["analyte"], row["id"]))

    return {
        "title": "\u0421\u0432\u043e\u0434\u043a\u0430 \u0434\u043b\u044f \u0432\u0438\u0437\u0438\u0442\u0430 \u043a \u0432\u0440\u0430\u0447\u0443",
        "period": {"from": from_date, "to": to_date},
        "facts": facts,
        "unverified_count": sum(1 for item in observations if not item.verified),
        "urgent_flags": [],
        "questions": [],
        "limitations": [
            "\u0421\u0432\u043e\u0434\u043a\u0430 \u043e\u043f\u0438\u0441\u044b\u0432\u0430\u0435\u0442 \u043d\u0430\u0431\u043b\u044e\u0434\u0435\u043d\u0438\u044f \u0438 \u043d\u0435 \u044f\u0432\u043b\u044f\u0435\u0442\u0441\u044f \u0434\u0438\u0430\u0433\u043d\u043e\u0437\u043e\u043c.",
            "\u041f\u0440\u0438\u0447\u0438\u043d\u043d\u043e\u0441\u0442\u044c, \u043b\u0435\u0447\u0435\u043d\u0438\u0435 \u0438 \u0434\u043e\u0437\u0438\u0440\u043e\u0432\u043a\u0438 \u043d\u0435 \u0432\u044b\u0432\u043e\u0434\u044f\u0442\u0441\u044f.",
            "\u041d\u0435\u0438\u0437\u043c\u0435\u0440\u0435\u043d\u043d\u044b\u0435 \u043f\u043e\u043a\u0430\u0437\u0430\u0442\u0435\u043b\u0438 \u043d\u0435 \u0437\u0430\u043f\u043e\u043b\u043d\u044f\u044e\u0442\u0441\u044f.",
        ],
    }


def _validate_date(value: str | None) -> None:
    if value is not None:
        date.fromisoformat(value)
