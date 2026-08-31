"""Governed metric overlay — aliases, modules, visuals, filters.

Does not replace METRIC_CATALOG. Existing IDs remain the canonical keys.
"""
from __future__ import annotations

import logging

from config.kpi_governance import (
    DIRECTION_OVERRIDE,
    FIELD_ALIASES,
    family_for,
    domain_for,
)
from metrics import METRIC_CATALOG, METRIC_VERSION, metric_meta
from semantic import attach_semantic

log = logging.getLogger("maha.metrics")

# MIS / workspace IDs that are not (yet) in METRIC_CATALOG.
EXTRA_CATALOG: dict[str, dict] = {
    "PEAK-01": {
        "id": "PEAK-01", "label": "Seasonal Peak Index",
        "formula": "peak_month_volume / avg_month_volume",
        "owner": "Operations", "unit": "index", "freshness": "Monthly",
        "certified": False, "version": METRIC_VERSION,
    },
    "SRO-REV": {
        "id": "SRO-REV", "label": "Top SRO Revenue",
        "formula": "Rank(Sum(stamp_duty+fee+cess) by SRO)",
        "owner": "Operations", "unit": "₹ Cr", "freshness": "Daily",
        "certified": False, "version": METRIC_VERSION,
    },
    "SRO-GROWTH": {
        "id": "SRO-GROWTH", "label": "Top SRO Growth",
        "formula": "(current_fy - prior_fy) / prior_fy by SRO",
        "owner": "Operations", "unit": "%", "freshness": "Daily",
        "certified": False, "version": METRIC_VERSION,
    },
    "SRO-LOW": {
        "id": "SRO-LOW", "label": "Low-performing SRO Achievement",
        "formula": "net / target * 100 (lowest offices)",
        "owner": "Operations", "unit": "%", "freshness": "Daily",
        "certified": False, "version": METRIC_VERSION,
    },
    # pdf-dict-v2 signed allocation. PAY-01 remains Count(challans). Formula is MIS _cr(challan).
    "PAY-06": {
        "id": "PAY-06", "label": "Challan Amount",
        "formula": "_cr(challan)",
        "owner": "Treasury", "unit": "₹ Cr", "freshness": "Daily",
        "certified": False, "version": "pdf-dict-v2",
    },
}

# Conflicting or dashboard-only names → governed canonical id.
# Do not silently rename METRIC_CATALOG keys; consumers keep old IDs as aliases.
# Source of field mappings: config.kpi_governance.FIELD_ALIASES (semantic gaps documented there).
ALIASES: dict[str, str] = {field: meta["canonical"] for field, meta in FIELD_ALIASES.items()}

PREFIX_MODULE = {
    "REV": "executive",
    "REG": "executive",
    "SRV": "office",
    "PEN": "executive",
    "RSK": "risk",
    "SYS": "executive",
    "DQA": "executive",
    "CAP": "office",
    "CIT": "citizen",
    "PAY": "executive",
    "NW": "fraud",
    "ZON": "asr",  # ZONE
    "PEE": "asr",  # PEER
    "ARE": "asr",  # AREA
    "SRO": "executive",
    "PEA": "executive",
}

PREFIX_MODULE_OVERRIDE = {
    "PEN-07": "refund",
    "PEN-08": "refund",
    "PEN-09": "refund",
    "SRV-10": "citizen",
    "SRV-11": "citizen",
    "SRV-03": "executive",
    "SRV-04": "office",
    "CIT-07": "citizen",
}

DEFAULT_FILTERS = {
    "REV": ["fy", "quarter", "month", "division", "district", "sro", "article", "urbanRural"],
    "REG": ["fy", "month", "division", "district", "sro", "urbanRural"],
    "SRV": ["fy", "division", "district", "sro"],
    "PEN": ["fy", "division", "district", "sro"],
    "RSK": ["fy", "division", "district", "sro"],
    "NW": ["fy", "district"],
    "CIT": ["fy", "district", "urbanRural"],
    "PAY": ["fy", "district"],
    "SYS": ["fy"],
    "DQA": ["fy"],
    "CAP": ["fy", "division", "district", "sro"],
    "ASR": ["fy", "district"],
}

RELATED_DEFAULTS = {
    "REV-06": ["REV-01", "REV-08", "REV-09", "REV-11", "REG-01"],
    "REV-08": ["REV-06", "REV-09", "REV-10", "REV-07"],
    "REV-09": ["REV-06", "REV-08", "REV-10"],
    "REV-10": ["REV-08", "REV-09", "REV-06"],
    "REG-01": ["REG-02", "REG-03", "SRV-10", "PEN-01"],
    "REG-08": ["REG-01", "REG-09", "SRV-10", "CIT-03", "CIT-05"],
    "PEN-01": ["PEN-02", "PEN-03", "PEN-07", "PEN-08", "SRV-03"],
    "PEN-07": ["PEN-01", "PEN-08"],
    "RSK-03": ["RSK-01", "RSK-02", "RSK-04", "NW-01"],
    "RSK-04": ["RSK-01", "RSK-02", "RSK-05", "RSK-08"],
    "NW-01": ["NW-02", "NW-07", "RSK-04"],
    "NW-02": ["NW-01", "RSK-04", "NW-07"],
    "SRV-03": ["PEN-01", "SRV-04", "CAP-02"],
    "SRV-04": ["CAP-02", "SRV-05", "CIT-06"],
    "CAP-02": ["SRV-04", "CAP-01", "CAP-03"],
    "CIT-03": ["CIT-01", "CIT-05", "SRV-10", "REG-08"],
    "CIT-05": ["CIT-03", "SRV-07", "REG-08"],
    "PAY-01": ["PAY-02", "PAY-04"],
    "PAY-02": ["PAY-01"],
    "SYS-01": ["SYS-02", "SYS-05", "SYS-06", "DQA-03"],
    "DQA-01": ["DQA-02", "DQA-03", "DQA-06"],
}

DIRECTION = {
    "REV": "higher_is_better",
    "REG": "higher_is_better",
    "SRV": "higher_is_better",
    "PEN": "lower_is_better",
    "RSK": "context",
    "SYS": "higher_is_better",
    "DQA": "higher_is_better",
    "CAP": "context",
    "CIT": "context",
    "PAY": "context",
    "NW": "lower_is_better",
}

STATUS_RULES = {
    "higher_is_better": [(95, "On Track"), (75, "At Risk"), (0, "Breached")],
    "lower_is_better": [(10, "On Track"), (25, "At Risk"), (100, "Breached")],
    "context": [(80, "On Track"), (50, "At Risk"), (0, "Watch")],
}


def resolve_metric_id(raw: str | None, *, log_alias: bool = True) -> str:
    if not raw:
        raise ValueError("metric id required")
    key = str(raw).strip()
    seen: set[str] = set()
    while key in ALIASES:
        if key in seen:
            raise ValueError(f"cyclic metric alias: {key}")
        seen.add(key)
        nxt = ALIASES[key]
        if log_alias:
            log.info("deprecated metric alias resolved %s -> %s", key, nxt)
        key = nxt
    return key


def _prefix(metric_id: str) -> str:
    if metric_id.startswith("ZONE"):
        return "ASR"
    if metric_id.startswith("PEER") or metric_id.startswith("AREA"):
        return "ASR"
    if metric_id.startswith("PEAK"):
        return "PEAK"
    pre = metric_id.split("-")[0]
    return pre if len(pre) <= 4 else pre[:3]


def module_for(metric_id: str) -> str:
    if metric_id in PREFIX_MODULE_OVERRIDE:
        return PREFIX_MODULE_OVERRIDE[metric_id]
    pre = metric_id[:3]
    return PREFIX_MODULE.get(pre, "executive")


def _base_record(metric_id: str) -> dict:
    if metric_id in METRIC_CATALOG:
        return dict(METRIC_CATALOG[metric_id])
    if metric_id in EXTRA_CATALOG:
        return dict(EXTRA_CATALOG[metric_id])
    return metric_meta(metric_id)


def known_ids() -> list[str]:
    ids = set(METRIC_CATALOG) | set(EXTRA_CATALOG)
    return sorted(ids)


def is_known(metric_id: str) -> bool:
    return metric_id in METRIC_CATALOG or metric_id in EXTRA_CATALOG


def modules_for(metric_id: str) -> list[str]:
    pre = _prefix(metric_id)
    mods = [
        "identity", "hero", "status", "target", "trend", "comparison",
        "related", "narrative", "actions", "export", "freshness",
    ]
    if pre == "SYS":
        mods.append("breakdown")
    else:
        mods += ["geography", "breakdown"]
    if pre in ("REV", "REG", "RSK", "NW", "CIT", "SRV", "PEN", "CAP", "PAY", "ASR", "SYS", "DQA"):
        mods.append("drivers")
    if pre in ("REV", "REG"):
        mods += ["waterfall", "mix", "heatmap", "funnel", "exceptions", "evidence"]
    if pre in ("SRV", "PEN", "CAP"):
        mods += ["waterfall", "heatmap", "funnel", "exceptions", "evidence", "boxplot", "simulation"]
    if pre == "SRO":
        mods += ["drivers", "boxplot"]
    if pre == "RSK":
        mods += ["waterfall", "heatmap", "funnel", "exceptions", "evidence"]
    if pre == "NW":
        mods += ["heatmap", "exceptions", "evidence", "network", "distribution"]
    if pre == "CIT":
        mods += ["funnel", "heatmap", "exceptions", "evidence"]
    if pre == "PAY":
        mods += ["waterfall", "funnel", "exceptions", "evidence"]
    if pre == "ASR":
        mods += ["exceptions", "evidence", "simulation", "distribution"]
    if pre == "SYS":
        mods += ["exceptions", "evidence"]
    if pre == "DQA":
        mods += ["heatmap", "exceptions", "evidence"]
    if pre in ("PEN",):
        mods += ["exceptions", "evidence"]
    if pre in ("REV", "REG", "RSK", "NW", "PEN", "CIT", "SRV", "CAP"):
        mods.append("sparkline")
    mods.append("lineage")
    if pre in ("RSK", "REG", "REV", "SRV", "PEN", "CAP"):
        mods.append("distribution")
    # PEN already gained exceptions/evidence above; keep unique order
    seen = []
    for m in mods:
        if m not in seen:
            seen.append(m)
    return seen


def _split_formula(formula: str | None) -> tuple[str | None, str | None]:
    if not formula or "/" not in formula:
        return formula, None
    left, right = formula.split("/", 1)
    return left.strip() or None, right.strip() or None


def get_governed_metric(metric_id: str) -> dict:
    canonical = resolve_metric_id(metric_id, log_alias=False)
    base = _base_record(canonical)
    pre = _prefix(canonical)
    fam = family_for(canonical)
    direction = DIRECTION_OVERRIDE.get(canonical) or DIRECTION.get(canonical[:3], DIRECTION.get(pre[:3], "context"))
    deprecated = [a for a, t in ALIASES.items() if t == canonical]
    related = list(RELATED_DEFAULTS.get(canonical) or [])
    if not related:
        stem = canonical.split("-")[0] + "-"
        related = [i for i in known_ids() if i.startswith(stem) and i != canonical][:5]
    num, den = _split_formula(base.get("formula"))
    dims = DEFAULT_FILTERS.get(canonical[:3], DEFAULT_FILTERS.get(pre, ["fy", "district"]))
    rec = {
        **base,
        "id": canonical,
        "canonical_id": canonical,
        "aliases": deprecated,
        "requested_id": metric_id,
        "name": base.get("label"),
        "short_name": base.get("label"),
        "description": base.get("formula"),
        "business_question": f"What is the current {base.get('label')} for the selected scope?",
        "domain": domain_for(canonical),
        "family": fam,
        "module": module_for(canonical),
        "workspace": None,
        "formula": base.get("formula"),
        "numerator": num,
        "denominator": den,
        "aggregation": "sum" if base.get("unit") in ("₹ Cr", "count") else "ratio",
        "grain": "district",
        "unit": base.get("unit"),
        "format": base.get("unit"),
        "dimensions": dims,
        "default_dimensions": ["fy", "district"],
        "drill_hierarchy": ["state", "division", "district", "sro", "entity"],
        "source_systems": ["districts_mart", "revenue_series", "certified_sandbox"],
        "source_datasets": ["districts", "revenue_series", "registration_facts"],
        "refresh_frequency": base.get("freshness"),
        "target_definition": "annual_target where applicable; otherwise policy threshold",
        "directionality": direction,
        "status_thresholds": STATUS_RULES.get(direction),
        "primary_visual": "trend" if pre in ("REV", "REG") else "breakdown",
        "secondary_visuals": ["geography", "breakdown"] if pre not in ("SYS", "DQA") else ["breakdown"],
        "owner": base.get("owner"),
        "technical_owner": "MAHA-NONDANI platform",
        "data_steward": base.get("owner"),
        "certification_status": "certified" if base.get("certified") else "sandbox",
        "metric_version": base.get("version") or METRIC_VERSION,
        "effective_from": METRIC_VERSION,
        "effective_to": None,
        "related_metrics": related,
        "driver_metrics": related[:3],
        "dependent_metrics": [],
        "permissions": {"module": module_for(canonical), "action": "read"},
        "data_classification": "official-sensitive",
        "pii_classification": "none",
        "active": True,
        "experimental": canonical in EXTRA_CATALOG,
        "deprecated": False,
        "is_active": True,
        "is_experimental": canonical in EXTRA_CATALOG,
        "deprecated_aliases": deprecated,
        "page_modules": modules_for(canonical),
        "alias_of": None if canonical == metric_id else canonical,
    }
    return attach_semantic(rec)
