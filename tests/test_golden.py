import pytest

from torion.kernel.intervals import classify


@pytest.mark.parametrize(
    ("value", "lo", "hi", "verified", "quality_ok", "expected"),
    [
        ("40", "10", "41", True, True, "IN_RANGE"),
        ("42", "10", "41", True, True, "HIGH"),
        ("9", "10", "41", True, True, "LOW"),
        ("42", "10", "41", False, True, "BLOCKED"),
        ("42", "10", "41", True, False, "BLOCKED"),
        ("42", None, "41", True, True, "INDETERMINATE"),
    ],
)
def test_interval_golden_statuses(value, lo, hi, verified, quality_ok, expected):
    assert (
        classify(
            value,
            lo,
            hi,
            verified=verified,
            quality_ok=quality_ok,
        )
        == expected
    )


def test_interval_golden_refuses_reversed_reference():
    with pytest.raises(ValueError, match="reversed interval"):
        classify("10", "41", "10")


def test_interval_golden_does_not_infer_missing_value():
    assert classify(None, "10", "41") == "MISSING"
