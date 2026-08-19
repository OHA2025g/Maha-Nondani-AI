"""Unit / format engine — shared tokens for API and UI."""
from __future__ import annotations

from typing import Any

UNIT_TOKEN = {
    "₹ Cr": "inr_crore",
    "₹ L": "inr_lakh",
    "₹": "inr",
    "₹ Cr/day": "inr_crore_per_day",
    "%": "percentage",
    "count": "count",
    "ratio": "ratio",
    "index": "ratio",
    "min": "minutes",
    "hours": "hours",
    "days": "days",
    "score": "score",
    "per 1k": "rate_per_1000",
    "per hr": "rate_per_hour",
    "FTE": "count",
    "ms": "milliseconds",
    "milliseconds": "milliseconds",
}


def token_for(unit: str | None) -> str:
    return UNIT_TOKEN.get(unit or "", "count")


def format_en_in(n: float | int) -> str:
    if isinstance(n, float) and abs(n - round(n)) > 1e-9:
        whole, frac = f"{n:.2f}".split(".")
        return _group(whole) + "." + frac
    return _group(str(int(round(float(n)))))


def _group(digits: str) -> str:
    sign = ""
    if digits.startswith("-"):
        sign, digits = "-", digits[1:]
    if len(digits) <= 3:
        return sign + digits
    last3 = digits[-3:]
    rest = digits[:-3]
    parts = []
    while rest:
        parts.append(rest[-2:])
        rest = rest[:-2]
    return sign + ",".join(reversed(parts)) + "," + last3


def format_value(value: Any, unit: str | None) -> str:
    if value is None:
        return "—"
    try:
        n = float(value)
    except (TypeError, ValueError):
        return str(value)
    tok = token_for(unit)
    core = format_en_in(n)
    if tok == "inr_crore":
        return f"₹{core} Cr"
    if tok == "inr_lakh":
        return f"₹{core} L"
    if tok == "inr":
        return f"₹{core}"
    if tok == "inr_crore_per_day":
        return f"₹{core} Cr/day"
    if tok == "percentage":
        return f"{n:.1f}%"
    if tok == "ratio":
        return f"{n:.2f}"
    if tok == "minutes":
        return f"{core} min"
    if tok == "hours":
        return f"{core} h"
    if tok == "days":
        return f"{core} d"
    if tok == "rate_per_1000":
        return f"{n:.2f} /1k"
    if tok == "rate_per_hour":
        return f"{core} /hr"
    if tok == "milliseconds":
        return f"{core} ms"
    if tok == "score":
        return core
    return core
