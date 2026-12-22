import hashlib
import json
from pathlib import Path
from typing import Any


def write_snapshot_manifest(snapshot: str | Path, output: str | Path) -> Path:
    snapshot_path = Path(snapshot)
    if not snapshot_path.exists():
        raise ValueError("MANIFEST_REFUSED: snapshot not found")
    try:
        payload: dict[str, Any] = json.loads(snapshot_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("MANIFEST_REFUSED: invalid snapshot") from exc
    if payload.get("data_class") != "SYNTHETIC_DEV_ONLY":
        raise ValueError("MANIFEST_REFUSED: unsupported data scope")
    digest = hashlib.sha256(snapshot_path.read_bytes()).hexdigest()
    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(
            {
                "schema_version": "1",
                "scope": "SYNTHETIC_DEV_ONLY",
                "snapshot": snapshot_path.name,
                "snapshot_sha256": digest,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return output_path
