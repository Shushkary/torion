import hashlib
import json
from pathlib import Path


def load_claim_registry(claims_path, manifest_path):
    p, m = Path(claims_path), Path(manifest_path)
    data = json.loads(m.read_text(encoding="utf-8"))
    expected = data.get("files", {}).get(p.name)
    if not expected or hashlib.sha256(p.read_bytes()).hexdigest() != expected:
        raise ValueError("claim registry hash mismatch")
    records = json.loads(p.read_text(encoding="utf-8")).get("records")
    if not isinstance(records, list):
        raise ValueError("invalid claim registry")
    return {r["id"]: r for r in records}


def author_claim_route(claim_id, mode, action, *, registry):
    r = registry.get(claim_id, {})
    return (
        "R_ONLY"
        if getattr(mode, "value", mode) == "RESEARCH"
        and action in ("READ_ATTRIBUTED", "PROPOSE_QUESTION")
        and r.get("route") == "R_ONLY"
        and r.get("clinical_action_allowed") is False
        else "BLOCKED"
    )
