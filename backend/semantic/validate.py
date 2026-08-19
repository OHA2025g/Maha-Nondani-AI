"""Validate the executable semantic layer against the governed catalog."""
from __future__ import annotations

from semantic.contracts import CONTRACTS
from semantic.dimensions import DIMENSIONS, query_keys
from semantic.drill import ENTITIES, drill_for, drill_level_valid
from semantic.filters import FAMILY_FILTERS, METRIC_FILTER_OVERRIDES, filters_for
from semantic.format_engine import format_value, token_for
from semantic.relations import EDGES, REL_TYPES, edges_for
from semantic.status_engine import STATUSES, metric_status
from semantic.visuals import VISUAL_TYPES, visuals_for


def validate_semantic(known: set[str]) -> list[str]:
    """Return issues. Empty list means the semantic layer is consistent."""
    issues: list[str] = []
    dim_ids = set(DIMENSIONS)
    qkeys = query_keys()
    known_dims = dim_ids | qkeys

    for did, spec in DIMENSIONS.items():
        if spec.get("id") != did:
            issues.append(f"dimension {did}: id mismatch")
        if not spec.get("query_key"):
            issues.append(f"dimension {did}: missing query_key")
        if not spec.get("sources"):
            issues.append(f"dimension {did}: missing sources")

    for fam, pack in FAMILY_FILTERS.items():
        for key in ("supported", "default", "required", "hidden"):
            for dim in pack.get(key) or []:
                if dim not in known_dims:
                    issues.append(f"FAMILY_FILTERS {fam}.{key} unknown dimension {dim}")
        for dim in pack.get("default") or []:
            if dim not in pack.get("supported", []):
                issues.append(f"FAMILY_FILTERS {fam}: default {dim} not in supported")
        for dim in pack.get("required") or []:
            if dim not in pack.get("supported", []):
                issues.append(f"FAMILY_FILTERS {fam}: required {dim} not in supported")

    for mid, pack in METRIC_FILTER_OVERRIDES.items():
        if mid not in known:
            issues.append(f"METRIC_FILTER_OVERRIDES unknown metric {mid}")
        filt = filters_for(mid)
        for dim in filt["supported"]:
            if dim not in known_dims:
                issues.append(f"{mid}: supported filter {dim} not in dimension registry")

    for src, rel, dst in EDGES:
        if rel not in REL_TYPES:
            issues.append(f"unknown relation type {rel} ({src}->{dst})")
        if src not in known:
            issues.append(f"relation from unknown metric {src}")
        if dst not in known:
            issues.append(f"relation to unknown metric {dst}")

    for mid in sorted(known):
        filt = filters_for(mid)
        for dim in filt["supported"] + filt["default"] + filt["required"] + filt["hidden"]:
            if dim not in known_dims:
                issues.append(f"{mid}: filter {dim} not in dimension registry")
        for vis in visuals_for(mid):
            if vis.get("metric_id") != mid:
                issues.append(f"{mid}: visual metric_id mismatch")
            vtype = vis.get("visual_type")
            if vtype not in VISUAL_TYPES:
                issues.append(f"{mid}: unknown visual_type {vtype}")
            if not vis.get("visual_id"):
                issues.append(f"{mid}: visual missing visual_id")
            if not vis.get("query"):
                issues.append(f"{mid}: visual {vis.get('visual_id')} missing query")
        for level in drill_for(mid):
            if not drill_level_valid(level):
                issues.append(f"{mid}: drill level {level} is not a dimension or entity")
        for edge in edges_for(mid):
            if edge["from"] not in known or edge["to"] not in known:
                issues.append(f"{mid}: relation edge references unknown id {edge}")

    for name, model in CONTRACTS.items():
        try:
            if name == "summary":
                model.model_validate({
                    "metric": {"id": "REV-06"},
                    "summary": {"value": 1, "current_value": 1, "status": "On Track"},
                    "scope": {"fy": "2025-26", "geoLevel": "state"},
                    "period": "2025-26",
                })
            elif name == "series":
                model.model_validate({"metric_id": "REV-06", "series": [{"period": "Apr", "value": 1}]})
            elif name == "breakdown":
                model.model_validate({"metric_id": "REV-06", "dimension": "district", "rows": []})
            elif name == "geo":
                model.model_validate({"metric_id": "REV-06", "points": []})
            elif name == "distribution":
                model.model_validate({"metric_id": "REV-06", "buckets": []})
            elif name == "drivers":
                model.model_validate({"metric_id": "REV-06", "drivers": []})
            elif name == "exceptions":
                model.model_validate({"metric_id": "REV-06", "exceptions": [], "count": 0})
            elif name == "evidence":
                model.model_validate({"metric_id": "REV-06", "evidence": []})
            elif name == "lineage":
                model.model_validate({"metric_id": "REV-06", "formula": "x"})
            elif name == "compare":
                model.model_validate({"metric_id": "REV-06", "current": {"fy": "2025-26", "value": 1}})
            else:
                model.model_validate({"metric_id": "REV-06"})
        except Exception as exc:
            issues.append(f"contract {name} failed to serialize: {exc}")

    if token_for("₹ Cr") != "inr_crore":
        issues.append("format token for ₹ Cr is not inr_crore")
    if format_value(None, "₹ Cr") != "—":
        issues.append("format_value(None) should be em dash")

    sample = metric_status(value=None, unit="₹ Cr", direction="higher_is_better")
    if sample not in STATUSES:
        issues.append(f"status engine returned unknown status {sample}")

    for ent in ENTITIES:
        if ent in DIMENSIONS:
            issues.append(f"entity {ent} collides with a dimension id")

    return issues
