from decimal import Decimal
from enum import Enum


class IntervalPolicy(str, Enum):
    BOTH = "BOTH"
    ULN_ONLY = "ULN_ONLY"
    LLN_ONLY = "LLN_ONLY"


def _d(v):
    if not isinstance(v, str):
        raise ValueError("decimal string required")
    x = Decimal(v)
    if not x.is_finite():
        raise ValueError("nonfinite")
    return x


def classify(
    value,
    lo,
    hi,
    *,
    verified=True,
    quality_ok=True,
    comparator="=",
    policy=IntervalPolicy.BOTH,
):
    if value is None:
        return "MISSING"
    if not verified or not quality_ok:
        return "BLOCKED"
    policy = IntervalPolicy(policy)
    if comparator not in ("=", "<", ">"):
        raise ValueError("unknown comparator")
    if policy is IntervalPolicy.BOTH and (lo is None or hi is None):
        return "INDETERMINATE"
    if policy is IntervalPolicy.ULN_ONLY and hi is None:
        return "INDETERMINATE"
    if policy is IntervalPolicy.LLN_ONLY and lo is None:
        return "INDETERMINATE"
    x = _d(value)
    lower = _d(lo) if lo is not None else None
    h = _d(hi) if hi is not None else None
    if lower is not None and h is not None and lower > h:
        raise ValueError("reversed interval")
    if comparator == "<":
        return (
            "IN_RANGE"
            if policy is IntervalPolicy.ULN_ONLY and x <= h
            else "INDETERMINATE"
        )
    if comparator == ">":
        return (
            "IN_RANGE"
            if policy is IntervalPolicy.LLN_ONLY and x >= lower
            else "INDETERMINATE"
        )
    if policy is not IntervalPolicy.ULN_ONLY and x < lower:
        return "LOW"
    if policy is not IntervalPolicy.LLN_ONLY and x > h:
        return "HIGH"
    return "IN_RANGE"
