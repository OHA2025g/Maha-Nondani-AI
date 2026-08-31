"""Query / filter validation and RBAC geo clamp for the metric engine."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from metric_errors import InvalidFilter, UnauthorizedScope
from semantic.dimensions import DIMENSIONS, query_keys
from semantic.drill import drill_for
from semantic.filters import filters_for

FY_RE = re.compile(r"^\d{4}-\d{2}$")
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_RANGE_DAYS = 366
DEFAULT_FY = "2025-26"

# Protocol params are not dimensions; they are still validated.
PROTOCOL = frozenset({
    "from", "to", "fy", "period", "division", "district", "sro",
    "dimension", "group_by", "compare_to", "compareFy",
    "geoLevel", "geoKey", "urbanRural", "article",
    "limit", "offset", "q", "domain", "module", "lang",
})

GEO_LEVELS = frozenset({"state", "division", "district", "sro"})


@dataclass
class MetricQuery:
    metric_id: str
    fy: str = DEFAULT_FY
    period: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    geo_level: str = "state"
    geo_key: str | None = "Maharashtra"
    division: str | None = None
    district: str | None = None
    sro: str | None = None
    dimension: str | None = None
    group_by: str | None = None
    compare_to: str | None = None
    urban_rural: str | None = None
    article: str | None = None
    extras: dict[str, str] = field(default_factory=dict)
    filters_pack: dict = field(default_factory=dict)
    clamped: bool = False
    rejected_keys: list[str] = field(default_factory=list)
    role: str | None = None

    def geo_tuple(self) -> tuple[str, str]:
        level = self.geo_level if self.geo_level in GEO_LEVELS else "state"
        key = self.geo_key or "Maharashtra"
        if level == "district" and self.district:
            key = self.district
        elif level == "division" and self.division:
            key = self.division
        elif level == "sro" and self.sro:
            key = self.sro
        return level, key


def _parse_iso(value: str, field: str, metric_id: str) -> date:
    if not ISO_RE.match(value):
        raise InvalidFilter(f"Invalid {field}; use YYYY-MM-DD", metric_id=metric_id, extra={"filter": field})
    return date.fromisoformat(value)


def parse_metric_query(metric_id: str, params: dict[str, Any] | None) -> MetricQuery:
    """Validate raw query params against the metric's filter pack. Reject unknown dimensions."""
    raw = {str(k): ("" if v is None else str(v)) for k, v in (params or {}).items() if v not in (None, "")}
    pack = filters_for(metric_id)
    supported = set(pack["supported"])
    hidden = set(pack["hidden"])
    dim_ids = set(DIMENSIONS)
    known_dim_keys = dim_ids | query_keys()

    rejected = []
    extras = {}
    for key, val in raw.items():
        if key in PROTOCOL:
            continue
        if key in known_dim_keys:
            if key not in supported and key not in hidden:
                rejected.append(key)
            else:
                extras[key] = val
            continue
        rejected.append(key)
    if "week" in raw:
        rejected.append("week")
    rejected = list(dict.fromkeys(rejected))
    if rejected:
        raise InvalidFilter(
            f"Unsupported filter(s) for {metric_id}: {', '.join(rejected)}",
            metric_id=metric_id,
            extra={"filter": rejected[0], "unsupported": rejected},
        )

    fy = raw.get("fy") or DEFAULT_FY
    period = raw.get("period")
    if period:
        if FY_RE.match(period):
            fy = period
        elif "month" in supported:
            extras["month"] = period
        elif period != fy:
            raise InvalidFilter(
                f"period={period} is not valid for {metric_id}",
                metric_id=metric_id,
                extra={"filter": "period"},
            )
    if not FY_RE.match(fy):
        raise InvalidFilter("fy must look like 2025-26", metric_id=metric_id, extra={"filter": "fy"})
    if "fy" in pack["required"] and not fy:
        raise InvalidFilter("fy is required", metric_id=metric_id, extra={"filter": "fy"})

    date_from = _parse_iso(raw["from"], "from", metric_id) if raw.get("from") else None
    date_to = _parse_iso(raw["to"], "to", metric_id) if raw.get("to") else None
    if date_from and date_to:
        if date_to < date_from:
            raise InvalidFilter("to must be on or after from", metric_id=metric_id, extra={"filter": "to"})
        if (date_to - date_from).days > MAX_RANGE_DAYS:
            raise InvalidFilter(
                f"Date range cannot exceed {MAX_RANGE_DAYS} days",
                metric_id=metric_id,
                extra={"filter": "to", "max_days": MAX_RANGE_DAYS},
            )
    elif date_from and not date_to:
        date_to = min(date.today(), date_from + timedelta(days=MAX_RANGE_DAYS))
    elif date_to and not date_from:
        date_from = date_to - timedelta(days=MAX_RANGE_DAYS)

    geo_level = raw.get("geoLevel") or "state"
    if geo_level == "state":
        if raw.get("sro"):
            geo_level = "sro"
        elif raw.get("district"):
            geo_level = "district"
        elif raw.get("division"):
            geo_level = "division"
    if geo_level not in GEO_LEVELS:
        raise InvalidFilter("geoLevel must be state|division|district|sro", metric_id=metric_id, extra={"filter": "geoLevel"})

    dimension = raw.get("dimension") or raw.get("group_by")
    if dimension:
        drill = set(drill_for(metric_id))
        if dimension not in supported and dimension not in hidden and dimension not in drill and dimension not in GEO_LEVELS:
            raise InvalidFilter(
                f"dimension/group_by={dimension} is not valid for {metric_id}",
                metric_id=metric_id,
                extra={"filter": "dimension"},
            )

    for key in ("division", "district", "sro", "urbanRural", "article"):
        if key in raw and key not in supported and key not in hidden:
            raise InvalidFilter(
                f"{key} is not supported on {metric_id}",
                metric_id=metric_id,
                extra={"filter": key},
            )

    return MetricQuery(
        metric_id=metric_id,
        fy=fy,
        period=period,
        date_from=date_from,
        date_to=date_to,
        geo_level=geo_level,
        geo_key=raw.get("geoKey") or "Maharashtra",
        division=raw.get("division"),
        district=raw.get("district"),
        sro=raw.get("sro"),
        dimension=dimension,
        group_by=raw.get("group_by"),
        compare_to=raw.get("compare_to") or raw.get("compareFy"),
        urban_rural=raw.get("urbanRural"),
        article=raw.get("article"),
        extras=extras,
        filters_pack=pack,
    )


def enforce_scope(rbac: dict, query: MetricQuery) -> MetricQuery:
    """Clamp or reject geo filters that escape the caller's jurisdiction.

    Broader-than-allowed (statewide default for a district user) is clamped.
    An explicit other district/division is unauthorized_scope.
    """
    role = rbac.get("role")
    query.role = role
    locked_div = rbac.get("division")
    locked_dist = rbac.get("district")

    if role in ("DIG",) and locked_div:
        if query.division and query.division != locked_div:
            raise UnauthorizedScope(
                "Division is outside your jurisdiction",
                metric_id=query.metric_id,
                extra={"requested": query.division, "allowed": locked_div},
            )
        if query.geo_level == "division" and query.geo_key and query.geo_key != locked_div:
            raise UnauthorizedScope(
                "Division is outside your jurisdiction",
                metric_id=query.metric_id,
                extra={"requested": query.geo_key, "allowed": locked_div},
            )
        if not query.division:
            query.division = locked_div
            query.clamped = True
        if query.geo_level == "state":
            query.geo_level = "division"
            query.geo_key = locked_div
            query.clamped = True

    if role in ("JDR", "SRO") and locked_dist:
        if query.district and query.district != locked_dist:
            raise UnauthorizedScope(
                "District is outside your jurisdiction",
                metric_id=query.metric_id,
                extra={"requested": query.district, "allowed": locked_dist},
            )
        if query.geo_level == "district" and query.geo_key and query.geo_key != locked_dist:
            raise UnauthorizedScope(
                "District is outside your jurisdiction",
                metric_id=query.metric_id,
                extra={"requested": query.geo_key, "allowed": locked_dist},
            )
        if locked_div and query.division and query.division != locked_div:
            raise UnauthorizedScope(
                "Division is outside your jurisdiction",
                metric_id=query.metric_id,
                extra={"requested": query.division, "allowed": locked_div},
            )
        query.district = locked_dist
        query.division = locked_div or query.division
        if query.geo_level in ("state", "division"):
            query.geo_level = "district"
            query.geo_key = locked_dist
            query.clamped = True
        elif not query.geo_key:
            query.geo_key = locked_dist
            query.clamped = True

    return query
