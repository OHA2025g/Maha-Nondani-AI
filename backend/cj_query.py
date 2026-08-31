"""Citizen Journey query validation and RBAC geo clamp."""
from __future__ import annotations

from typing import Any

from metric_errors import UnauthorizedScope

CJ_GEO_KEYS = frozenset({"division", "district", "sro"})


def enforce_cj_scope(rbac: dict, params: dict[str, Any] | None) -> dict[str, Any]:
    """Clamp or reject geo filters that escape the caller's jurisdiction.

    Broader-than-allowed defaults are clamped to the user's division/district.
    An explicit other division/district is unauthorized_scope.
    """
    raw = dict(params or {})
    role = rbac.get("role")
    locked_div = rbac.get("division")
    locked_dist = rbac.get("district")

    if role == "DIG" and locked_div:
        if raw.get("division") and raw["division"] != locked_div:
            raise UnauthorizedScope(
                "Division is outside your jurisdiction",
                extra={"requested": raw["division"], "allowed": locked_div},
            )
        if not raw.get("division"):
            raw["division"] = locked_div

    if role in ("JDR", "SRO") and locked_dist:
        if raw.get("district") and raw["district"] != locked_dist:
            raise UnauthorizedScope(
                "District is outside your jurisdiction",
                extra={"requested": raw["district"], "allowed": locked_dist},
            )
        if locked_div and raw.get("division") and raw["division"] != locked_div:
            raise UnauthorizedScope(
                "Division is outside your jurisdiction",
                extra={"requested": raw["division"], "allowed": locked_div},
            )
        raw["district"] = locked_dist
        if locked_div:
            raw["division"] = locked_div

    return raw
