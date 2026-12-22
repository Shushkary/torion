from pathlib import Path
import pytest
from torion.kernel.intervals import classify
from torion.kernel.units import canonical_unit, convert
from torion.kernel.claims import load_claim_registry, author_claim_route
from torion.kernel.modes import Mode, clinical_allowed, normalize_mode
from torion.domain.access import AccessGrant, Consent
from datetime import datetime, timezone

ROOT = Path(__file__).parents[1]


def test_one_sided_boundaries():
    assert classify("41", None, "41", policy="ULN_ONLY") == "IN_RANGE"
    assert classify("41.01", None, "41", policy="ULN_ONLY") == "HIGH"
    assert classify("1", "1", None, policy="LLN_ONLY") == "IN_RANGE"
    assert classify(".99", "1", None, policy="LLN_ONLY") == "LOW"


def test_censored():
    assert classify("5", None, "41", comparator="<", policy="ULN_ONLY") == "IN_RANGE"
    assert classify("5", "5", None, comparator=">", policy="LLN_ONLY") == "IN_RANGE"
    assert classify("5", "1", "41", comparator="<") == "INDETERMINATE"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("\u0415\u0434/\u043b", "U/L"),
        ("\u041c\u0415/\u043b", "U/L"),
        ("\u043c\u043a\u043a\u0430\u0442/\u043b", "ukat/L"),
        ("\u043c\u043a\u043c\u043e\u043b\u044c/\u043b", "umol/L"),
        ("\u00d710^9/\u043b", "10^9/L"),
        ("\u0433/\u043b", "g/L"),
    ],
)
def test_units(raw, expected):
    assert canonical_unit(raw) == expected


def test_conversion():
    assert (
        convert("60", "\u0415\u0434/\u043b", "\u043c\u043a\u043a\u0430\u0442/\u043b")
        == 1
    )
    with pytest.raises(ValueError):
        convert("1", "\u0433/\u043b", "U/L")


def test_claim_route():
    registry = load_claim_registry(
        ROOT / "TORION_MATRIX_William_claims_v1_0.json",
        ROOT / "TORION_MATRIX_manifest_v1.1.json",
    )
    assert (
        author_claim_route("AW01", "RESEARCH", "READ_ATTRIBUTED", registry=registry)
        == "R_ONLY"
    )
    assert (
        author_claim_route(
            "AW01", "INFORMATIONAL", "READ_ATTRIBUTED", registry=registry
        )
        == "BLOCKED"
    )


def test_clinical_mode_is_always_blocked():
    assert normalize_mode("PERSONAL") is Mode.INFORMATIONAL
    assert normalize_mode("RESEARCH") is Mode.RESEARCH
    assert clinical_allowed(Mode.INFORMATIONAL) is False
    assert clinical_allowed(Mode.RESEARCH) is False
    assert clinical_allowed(Mode.CLINICAL) is False

    with pytest.raises(ValueError):
        normalize_mode("UNKNOWN")


def test_e2_access_records_reject_unsafe_scope_and_incomplete_revoke():
    granted = datetime(2026, 1, 1, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="consent purpose"):
        Consent("c1", "t1", "s1", "CLINICAL", "ACTIVE", granted, None, 1)
    with pytest.raises(ValueError, match="revoked_at"):
        Consent("c1", "t1", "s1", "RESEARCH", "REVOKED", granted, None, 1)
    with pytest.raises(ValueError, match="access role"):
        AccessGrant("actor", "tenant", "subject", "ADMIN", "c1")
