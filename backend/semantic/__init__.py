"""Semantic layer facade."""
from __future__ import annotations

from semantic.drill import drill_for
from semantic.filters import filters_for
from semantic.format_engine import token_for
from semantic.relations import edges_for, related_ids
from semantic.visuals import visuals_for


def attach_semantic(rec: dict) -> dict:
    mid = rec.get("canonical_id") or rec.get("id")
    filt = filters_for(mid)
    rec["filters"] = filt
    rec["dimensions"] = filt["supported"]
    rec["default_dimensions"] = filt["default"]
    rec["required_filters"] = filt["required"]
    rec["hidden_filters"] = filt["hidden"]
    rec["scope_restrictions"] = filt["scope_restrictions"]
    rec["drill_hierarchy"] = drill_for(mid)
    rec["visuals"] = visuals_for(mid)
    if rec["visuals"]:
        rec["primary_visual"] = rec["visuals"][0]["visual_type"]
        rec["secondary_visuals"] = [v["visual_type"] for v in rec["visuals"][1:3]]
    rec["relation_edges"] = edges_for(mid)
    edge_related = related_ids(mid)
    defaults = list(rec.get("related_metrics") or [])
    merged = []
    for rid in list(edge_related) + defaults:
        if rid and rid not in merged and rid != mid:
            merged.append(rid)
    if merged:
        rec["related_metrics"] = merged
        rec["driver_metrics"] = [
            e["from"] for e in rec["relation_edges"]
            if e["type"] == "driver_of" and e["to"] == mid
        ][:5]
        rec["dependent_metrics"] = [
            e["to"] for e in rec["relation_edges"]
            if e["type"] in ("driver_of", "parent_of", "child_of") and e["from"] == mid
        ][:5]
    rec["format_token"] = token_for(rec.get("unit"))
    return rec
