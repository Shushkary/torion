import hashlib
import json
from pathlib import Path
from typing import Any

from torion.adapters.storage.json_store import JsonObservationStore
from torion.kernel.passport import passport


def replay_snapshot(manifest_path: str | Path) -> dict[str, Any]:
    manifest_file = Path(manifest_path)
    if not manifest_file.exists():
        raise ValueError("REPLAY_UNAVAILABLE: manifest not found")
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("REPLAY_UNAVAILABLE: invalid manifest") from exc
    if manifest.get("schema_version") != "1":
        raise ValueError("REPLAY_UNAVAILABLE: unsupported manifest schema")
    if manifest.get("scope") != "SYNTHETIC_DEV_ONLY":
        raise ValueError("REPLAY_UNAVAILABLE: unsupported data scope")
    snapshot_name = manifest.get("snapshot")
    expected_digest = manifest.get("snapshot_sha256")
    if not isinstance(snapshot_name, str) or not isinstance(expected_digest, str):
        raise ValueError("REPLAY_UNAVAILABLE: incomplete manifest")
    snapshot = (manifest_file.parent / snapshot_name).resolve()
    if not snapshot.exists():
        raise ValueError("REPLAY_UNAVAILABLE: snapshot not found")
    actual_digest = hashlib.sha256(snapshot.read_bytes()).hexdigest()
    if actual_digest != expected_digest:
        raise ValueError("REPLAY_UNAVAILABLE: snapshot digest mismatch")
    store = JsonObservationStore(snapshot)
    return {
        "status": "REPLAY_OK",
        "manifest": manifest_file.name,
        "snapshot": snapshot.name,
        "snapshot_sha256": actual_digest,
        "passport": passport(store.load()),
    }
