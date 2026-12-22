import json
from pathlib import Path
from typing import Iterable
from torion.domain.observations import Observation
from torion.domain.staging import StagedObservation


class JsonObservationStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def _read(self) -> dict:
        if not self.path.exists():
            return {
                "schema_version": "1",
                "data_class": "SYNTHETIC_DEV_ONLY",
                "observations": [],
                "staging": [],
            }
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        if payload.get("schema_version") != "1":
            raise ValueError("unsupported store schema")
        if payload.get("data_class") != "SYNTHETIC_DEV_ONLY":
            raise ValueError("unsupported data scope")
        payload.setdefault("staging", [])
        return payload

    def load(self) -> list[Observation]:
        return [Observation(**item) for item in self._read().get("observations", [])]

    def load_staging(self) -> list[StagedObservation]:
        return [StagedObservation(**item) for item in self._read().get("staging", [])]

    def save_state(
        self, observations: Iterable[Observation], staging: Iterable[StagedObservation]
    ) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": "1",
            "data_class": "SYNTHETIC_DEV_ONLY",
            "observations": [item.as_dict() for item in observations],
            "staging": [item.as_dict() for item in staging],
        }
        self.path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    def save(self, observations: Iterable[Observation]) -> None:
        self.save_state(observations, self.load_staging())
