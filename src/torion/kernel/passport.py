from typing import Iterable
from torion.domain.observations import Observation
from torion.kernel.intervals import classify


def finding(observation: Observation) -> dict:
    status = classify(
        observation.value,
        observation.reference_lo,
        observation.reference_hi,
        verified=observation.verified,
        quality_ok=observation.quality_ok,
        comparator=observation.comparator,
        policy=observation.reference_policy,
    )
    return {"observation": observation.as_dict(), "status": status}


def passport(observations: Iterable[Observation]) -> dict:
    findings = [finding(item) for item in observations]
    findings.sort(
        key=lambda item: (
            item["observation"]["observed_at"],
            item["observation"]["analyte"],
            item["observation"]["revision"],
        )
    )
    return {
        "title": "\u041f\u0430\u0441\u043f\u043e\u0440\u0442 \u0437\u043d\u0430\u0447\u0435\u043d\u0438\u0439",
        "findings": findings,
        "not_measured": "\u041e\u0442\u0441\u0443\u0442\u0441\u0442\u0432\u0443\u044e\u0449\u0438\u0435 \u043f\u043e\u043a\u0430\u0437\u0430\u0442\u0435\u043b\u0438 \u043d\u0435 \u0437\u0430\u043f\u043e\u043b\u043d\u044f\u044e\u0442\u0441\u044f \u0430\u0432\u0442\u043e\u043c\u0430\u0442\u0438\u0447\u0435\u0441\u043a\u0438.",
    }


def comparable_key(observation: Observation) -> tuple[str, str, str, str]:
    return (
        observation.analyte,
        observation.matrix,
        observation.unit,
        observation.method_status,
    )


def trend(observations: Iterable[Observation], analyte: str) -> dict:
    selected = [item for item in observations if item.analyte == analyte]
    groups: dict[tuple[str, str, str, str], list[Observation]] = {}
    for item in selected:
        groups.setdefault(comparable_key(item), []).append(item)
    return {
        "analyte": analyte,
        "series": [
            {
                "comparable_key": list(key),
                "points": [
                    {
                        "observed_at": item.observed_at,
                        "value": item.value,
                        "status": finding(item)["status"],
                        "revision": item.revision,
                    }
                    for item in sorted(group, key=lambda value: value.observed_at)
                ],
            }
            for key, group in sorted(groups.items())
        ],
        "note": "\u0421\u0435\u0440\u0438\u0438 \u0441 \u0440\u0430\u0437\u043d\u044b\u043c\u0438 \u043c\u0430\u0442\u0440\u0438\u0446\u0430\u043c\u0438, \u0435\u0434\u0438\u043d\u0438\u0446\u0430\u043c\u0438 \u0438\u043b\u0438 \u043c\u0435\u0442\u043e\u0434\u0430\u043c\u0438 \u043d\u0435 \u043e\u0431\u044a\u0435\u0434\u0438\u043d\u044f\u044e\u0442\u0441\u044f.",
    }
