"""Metric-aware filter packs. Query keys must exist in DIMENSIONS."""
from __future__ import annotations

from semantic.dimensions import DIMENSIONS

_HIDDEN = ["geoLevel", "geoKey"]
_SCOPE = ["rbac_jurisdiction"]

FAMILY_FILTERS: dict[str, dict] = {
    "REV": {
        "supported": ["fy", "year", "quarter", "month", "division", "district", "sro", "article", "urbanRural", "channel", "propertyType"],
        "default": ["fy", "district"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "REG": {
        "supported": ["fy", "month", "division", "district", "sro", "article", "urbanRural", "propertyType", "landType", "channel", "gender", "ageGroup"],
        "default": ["fy", "district"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "SRV": {
        "supported": ["fy", "division", "district", "sro", "slot", "channel", "officer", "serviceType"],
        "default": ["fy", "district"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "PEN": {
        "supported": ["fy", "division", "district", "sro", "ageBucket", "officer"],
        "default": ["fy", "district"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "CAP": {
        "supported": ["fy", "division", "district", "sro", "slot", "officer"],
        "default": ["fy", "district"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "RSK": {
        "supported": ["fy", "division", "district", "sro", "riskBand", "riskReason", "reviewStatus", "article", "propertyType"],
        "default": ["fy", "district"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "PAY": {
        "supported": ["fy", "district", "sro", "defaceStatus", "valueRange"],
        "default": ["fy", "district"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "CIT": {
        "supported": ["fy", "district", "urbanRural", "channel", "journeyStage"],
        "default": ["fy", "district"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "SYS": {
        "supported": ["fy", "system"],
        "default": ["fy"],
        "required": ["fy"],
        "hidden": _HIDDEN + ["division", "district", "sro"],
        "scope_restrictions": ["hq_or_it"],
    },
    "DQA": {
        "supported": ["fy", "district", "qualityDimension"],
        "default": ["fy"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "NW": {
        "supported": ["fy", "division", "district", "sro", "network", "entity", "entityType", "investigationStatus"],
        "default": ["fy", "district"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "ASR": {
        "supported": ["fy", "district", "zone", "urbanRural"],
        "default": ["fy", "district"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "PEAK": {
        "supported": ["fy", "month", "quarter", "year", "district"],
        "default": ["fy"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "PAY": {
        "supported": ["fy", "district", "sro", "defaceStatus", "valueRange"],
        "default": ["fy", "district"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
    "SRO": {
        "supported": ["fy", "division", "district", "sro"],
        "default": ["fy", "district"],
        "required": ["fy"],
        "hidden": _HIDDEN,
        "scope_restrictions": _SCOPE,
    },
}

METRIC_FILTER_OVERRIDES: dict[str, dict] = {
    "REV-06": {
        "supported": ["fy", "month", "division", "district", "sro", "article", "landType", "channel", "urbanRural"],
        "default": ["fy", "district"],
        "required": ["fy"],
    },
    "RSK-01": {
        "supported": ["fy", "division", "district", "sro", "riskBand", "riskReason", "article", "propertyType"],
        "default": ["fy", "district"],
        "required": ["fy"],
    },
    "PEN-07": {
        "supported": ["fy", "division", "district", "sro", "refundStage", "refundReason", "officer"],
        "default": ["fy", "district"],
        "required": ["fy"],
    },
    "PEN-08": {
        "supported": ["fy", "division", "district", "sro", "refundStage", "ageBucket"],
        "default": ["fy", "district"],
        "required": ["fy"],
    },
    "CIT-03": {
        "supported": ["fy", "district", "urbanRural", "channel", "journeyStage"],
        "default": ["fy"],
        "required": ["fy"],
    },
    "PAY-01": {
        "supported": ["fy", "district", "sro", "defaceStatus", "valueRange"],
        "default": ["fy", "district"],
        "required": ["fy"],
    },
    "DQA-07": {
        "supported": ["fy", "district", "sro", "qualityDimension"],
        "default": ["fy"],
        "required": ["fy"],
    },
}


def _family_key(metric_id: str) -> str:
    if metric_id.startswith(("ZONE", "PEER", "AREA")):
        return "ASR"
    pre = metric_id.split("-")[0]
    if pre in FAMILY_FILTERS:
        return pre
    return "REV"


def filters_for(metric_id: str) -> dict:
    base = dict(FAMILY_FILTERS[_family_key(metric_id)])
    over = METRIC_FILTER_OVERRIDES.get(metric_id) or {}
    out = {
        "supported": list(over.get("supported") or base["supported"]),
        "default": list(over.get("default") or base["default"]),
        "required": list(over.get("required") or base["required"]),
        "hidden": list(over.get("hidden") or base.get("hidden") or _HIDDEN),
        "scope_restrictions": list(over.get("scope_restrictions") or base.get("scope_restrictions") or _SCOPE),
    }
    known = set(DIMENSIONS) | {d["query_key"] for d in DIMENSIONS.values()}
    # supported entries are query keys
    for key in ("supported", "default", "required", "hidden"):
        out[key] = [k for k in out[key] if k in known]
    return out
