"""Family drill hierarchies. Levels must be dimensions or named entities."""
from __future__ import annotations

from semantic.dimensions import DIMENSIONS

# Named entities that are not filter dimensions but are valid drill stops.
ENTITIES = {
    "state": {"kind": "entity", "next_query": "geoLevel=state"},
    "transaction": {"kind": "entity", "source": "network_transactions (NW) | executive.drill transactions_sample (REV/REG) | fraud_networks.edges fallback"},
    "case": {"kind": "entity", "source": "risk_cases | refund_cases | cases"},
    "relationship": {"kind": "entity", "source": "fraud_networks.edges"},
    "evidence": {"kind": "entity", "source": "/api/metrics/{id}/evidence"},
    "journey": {"kind": "entity", "source": "citizen_journey.funnel"},
    "session": {"kind": "entity", "source": "not a dedicated collection; case/session via cases"},
    "micro_market": {"kind": "entity", "source": "asr_zones"},
    "property": {"kind": "entity", "source": "fraud_networks property nodes / asr comparables"},
    "comparable": {"kind": "entity", "source": "asr_zones.comparable_count"},
}

FAMILY_DRILL: dict[str, list[str]] = {
    "REV": ["state", "division", "district", "sro", "article", "transaction"],
    "REG": ["state", "division", "district", "sro", "article", "transaction"],
    "SRV": ["state", "division", "district", "sro", "serviceType", "case"],
    "PEN": ["state", "division", "district", "sro", "ageBucket", "case"],
    "CAP": ["state", "division", "district", "sro", "slot", "case"],
    "RSK": ["state", "division", "district", "sro", "riskBand", "case"],
    "CIT": ["state", "district", "journey", "journeyStage", "channel", "session"],
    "SYS": ["state", "system"],
    "DQA": ["state", "district", "qualityDimension"],
    "PAY": ["state", "district", "sro", "defaceStatus"],
    "NW": ["state", "district", "network", "entity", "relationship", "transaction", "evidence"],
    "ASR": ["state", "district", "zone", "micro_market", "property", "comparable"],
    "PEAK": ["state", "district", "month"],
    "SRO": ["state", "division", "district", "sro"],
}

# Refund-specific (PEN-07/08/09)
METRIC_DRILL_OVERRIDES: dict[str, list[str]] = {
    "PEN-05": ["state", "division", "district", "sro", "ageBucket", "case"],
    "PEN-07": ["state", "district", "sro", "refundStage", "case"],
    "PEN-08": ["state", "district", "sro", "refundStage", "case"],
    "PEN-09": ["state", "district", "sro", "case"],
}


def _family(metric_id: str) -> str:
    if metric_id.startswith(("ZONE", "PEER", "AREA")):
        return "ASR"
    pre = metric_id.split("-")[0]
    return pre if pre in FAMILY_DRILL else "REV"


def drill_for(metric_id: str) -> list[str]:
    return list(METRIC_DRILL_OVERRIDES.get(metric_id) or FAMILY_DRILL[_family(metric_id)])


_GEO = ("state", "division", "district", "sro")
_DRILL_EXTRAS = frozenset({
    "article", "ageBucket", "serviceType", "slot", "riskBand",
    "network", "entity", "refundStage", "defaceStatus",
    "officer", "qualityDimension", "zone", "investigationStatus",
})


def breakdown_dimension(metric_id: str, geo_level: str | None, extras: dict | None = None) -> str:
    """Row dimension at the current grain. Follows drill.py; does not invent catalog IDs."""
    path = drill_for(metric_id)
    extra = extras or {}
    pos = 0
    level = geo_level or "state"
    if level in path:
        pos = path.index(level)
    elif level in _GEO:
        for i, stop in enumerate(path):
            if stop in _GEO:
                pos = i
                if stop == level:
                    break
    for i, stop in enumerate(path):
        if stop not in _DRILL_EXTRAS:
            continue
        if extra.get(stop):
            pos = max(pos, i)
    nxt = pos + 1
    if nxt < len(path):
        return path[nxt]
    return path[-1]


def drill_level_valid(level: str) -> bool:
    return level in DIMENSIONS or level in ENTITIES or level in {d["query_key"] for d in DIMENSIONS.values()}
