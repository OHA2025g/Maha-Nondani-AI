"""Governed status engine. Cards must not invent red/green rules."""
from __future__ import annotations

from typing import Any

ON_TRACK = "On Track"
WATCH = "Watch"
AT_RISK = "At Risk"
CRITICAL = "Critical"
NOT_APPLICABLE = "Not Applicable"
INSUFFICIENT = "Insufficient Data"

STATUSES = (ON_TRACK, WATCH, AT_RISK, CRITICAL, NOT_APPLICABLE, INSUFFICIENT)

# Achievement / percentage bands (0-100).
HIGHER_BANDS = [(95, ON_TRACK), (85, WATCH), (70, AT_RISK), (0, CRITICAL)]
LOWER_BANDS = [(10, ON_TRACK), (20, WATCH), (35, AT_RISK), (100, CRITICAL)]


def _band_higher(score: float) -> str:
    for thresh, label in HIGHER_BANDS:
        if score >= thresh:
            return label
    return CRITICAL


def _band_lower(score: float) -> str:
    for thresh, label in LOWER_BANDS:
        if score <= thresh:
            return label
    return CRITICAL


def metric_status(
    *,
    value: Any,
    unit: str | None,
    direction: str | None,
    target: Any = None,
    certified: bool | None = True,
    experimental: bool | None = False,
) -> str:
    if value is None:
        return INSUFFICIENT
    try:
        v = float(value)
    except (TypeError, ValueError):
        return INSUFFICIENT

    direction = direction or "context"

    if target not in (None, 0, 0.0):
        try:
            t = float(target)
        except (TypeError, ValueError):
            t = None
        else:
            if t:
                ratio = (v / t) * 100
                if direction == "lower_is_better":
                    if ratio <= 100:
                        return ON_TRACK
                    if ratio <= 115:
                        return WATCH
                    if ratio <= 130:
                        return AT_RISK
                    return CRITICAL
                return _band_higher(ratio)

    if unit == "%":
        if direction == "lower_is_better":
            return _band_lower(v)
        if direction == "higher_is_better":
            return _band_higher(v)
        return WATCH if 40 <= v <= 80 else (_band_higher(v) if v > 80 else AT_RISK)

    if direction == "context" or experimental:
        return WATCH if certified else NOT_APPLICABLE

    if direction == "lower_is_better":
        return WATCH
    if direction == "higher_is_better":
        return WATCH
    return NOT_APPLICABLE
