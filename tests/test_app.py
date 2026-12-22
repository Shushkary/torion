import hashlib
import json

import pytest

from torion.domain.observations import Observation
from torion.domain.staging import StagedObservation
from torion.kernel.passport import passport, trend
from torion.kernel.visit_summary import build_visit_summary
from torion.adapters.replay import replay_snapshot
from torion.adapters.manifest import write_snapshot_manifest
from torion.adapters.storage.json_store import JsonObservationStore


def make(**changes):
    values = dict(
        id="obs-1",
        analyte="ALT",
        matrix="serum",
        form="liquid",
        property="concentration",
        unit="U/L",
        value="40",
        method_status="VERIFIED",
        provenance="SYNTHETIC",
        reference_lo=None,
        reference_hi="41",
        reference_policy="ULN_ONLY",
        comparator="=",
        observed_at="2026-01-01",
        revision=1,
        verified=True,
        quality_ok=True,
        source_line="fixture:1",
    )
    values.update(changes)
    return Observation(**values)


def test_passport_preserves_one_sided_status():
    assert passport([make()])["findings"][0]["status"] == "IN_RANGE"


def test_trend_separates_incompatible_series():
    result = trend(
        [
            make(),
            make(id="obs-2", matrix="plasma", observed_at="2026-02-01", value="42"),
        ],
        "ALT",
    )
    assert len(result["series"]) == 2


def test_json_store_round_trip(tmp_path):
    store = JsonObservationStore(tmp_path / "observations.json")
    store.save([make()])
    assert store.load()[0] == make()


def test_json_store_rejects_non_synthetic_scope(tmp_path):
    store_path = tmp_path / "personal.json"
    store_path.write_text(
        json.dumps(
            {
                "schema_version": "1",
                "data_class": "PERSONAL",
                "observations": [],
                "staging": [],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="unsupported data scope"):
        JsonObservationStore(store_path).load()


def test_staging_round_trip_and_status(tmp_path):
    store = JsonObservationStore(tmp_path / "store.json")
    record = StagedObservation("st-1", "synthetic.pdf", "line 4", {"analyte": "ALT"})
    store.save_state([], [record])
    assert store.load_staging()[0].status == "UNVERIFIED"


def test_visit_summary_excludes_unverified_and_rejects_reversed_period():
    verified = make(observed_at="2026-01-02")
    unverified = make(id="obs-2", verified=False, observed_at="2026-01-03")
    summary = build_visit_summary([verified, unverified])
    assert [item["id"] for item in summary["facts"]] == ["obs-1"]
    assert summary["unverified_count"] == 1

    with pytest.raises(ValueError, match="from_date"):
        build_visit_summary([], from_date="2026-02-01", to_date="2026-01-01")


def test_replay_requires_matching_synthetic_snapshot_digest(tmp_path):
    snapshot = tmp_path / "snapshot.json"
    JsonObservationStore(snapshot).save([make()])
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "schema_version": "1",
                "scope": "SYNTHETIC_DEV_ONLY",
                "snapshot": snapshot.name,
                "snapshot_sha256": hashlib.sha256(snapshot.read_bytes()).hexdigest(),
            }
        ),
        encoding="utf-8",
    )
    assert replay_snapshot(manifest)["status"] == "REPLAY_OK"

    tampered = json.loads(manifest.read_text(encoding="utf-8"))
    tampered["snapshot_sha256"] = "0" * 64
    manifest.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError, match="REPLAY_UNAVAILABLE"):
        replay_snapshot(manifest)


def test_manifest_generation_rejects_non_synthetic_snapshot(tmp_path):
    snapshot = tmp_path / "snapshot.json"
    snapshot.write_text(json.dumps({"data_class": "PERSONAL"}), encoding="utf-8")
    with pytest.raises(ValueError, match="MANIFEST_REFUSED"):
        write_snapshot_manifest(snapshot, tmp_path / "manifest.json")
