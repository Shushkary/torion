from decimal import Decimal, localcontext

UNIT_ALIASES = {
    "U/L": "U/L",
    "\u0415\u0434/\u043b": "U/L",
    "\u0415\u0414/\u041b": "U/L",
    "\u041c\u0415/\u043b": "U/L",
    "\u043c\u043a\u043a\u0430\u0442/\u043b": "ukat/L",
    "\u00b5kat/L": "ukat/L",
    "\u043c\u043a\u043c\u043e\u043b\u044c/\u043b": "umol/L",
    "\u043c\u043c\u043e\u043b\u044c/\u043b": "mmol/L",
    "\u0433/\u043b": "g/L",
    "\u00d710^9/\u043b": "10^9/L",
    "10^9/\u043b": "10^9/L",
    "10^9/L": "10^9/L",
    "1": "1",
}


def canonical_unit(value: str) -> str:
    try:
        return UNIT_ALIASES[value.strip()]
    except (AttributeError, KeyError) as exc:
        raise ValueError("unknown unit") from exc


def convert(value: str, source: str, target: str) -> Decimal:
    amount = Decimal(value)
    source = canonical_unit(source)
    target = canonical_unit(target)
    if source == target:
        return amount
    with localcontext() as context:
        context.prec = 34
        if source == "U/L" and target == "ukat/L":
            return amount / Decimal("60")
        if source == "ukat/L" and target == "U/L":
            return amount * Decimal("60")
    raise ValueError("conversion not approved")
