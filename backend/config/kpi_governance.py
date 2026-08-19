"""KPI governance tables — families, collisions, aliases, allowed vocabularies.

Canonical metric IDs remain `metrics.METRIC_CATALOG` keys (`pdf-dict-v1`).
This module does not invent formulas and does not silently merge conflicting meanings.
"""
from __future__ import annotations

FAMILIES: dict[str, dict] = {
    "REV": {"name": "Revenue", "module_default": "executive"},
    "REG": {"name": "Registration", "module_default": "executive"},
    "SRV": {"name": "Service", "module_default": "office"},
    "PEN": {"name": "Pendency", "module_default": "executive"},
    "CAP": {"name": "Capacity", "module_default": "office"},
    "RSK": {"name": "Risk", "module_default": "risk"},
    "PAY": {"name": "Payment", "module_default": "executive"},
    "CIT": {"name": "Citizen", "module_default": "citizen"},
    "SYS": {"name": "System", "module_default": "executive"},
    "DQA": {"name": "Data Quality", "module_default": "executive"},
    "NW": {"name": "Network/Fraud", "module_default": "fraud"},
    "ASR": {"name": "ASR / Valuation", "module_default": "asr", "note": "Family for ZONE/PEER/AREA; those prefixes are not renamed."},
    "ZONE": {"name": "ASR zone evidence", "module_default": "asr", "parent": "ASR"},
    "PEER": {"name": "ASR peer coverage", "module_default": "asr", "parent": "ASR"},
    "AREA": {"name": "ASR micro-markets", "module_default": "asr", "parent": "ASR"},
    "PEAK": {"name": "MIS seasonal demand", "module_default": "executive", "experimental": True},
    "SRO": {"name": "MIS office ranking", "module_default": "executive", "experimental": True},
}

ALLOWED_DOMAINS = frozenset(FAMILIES)
ALLOWED_FAMILIES = ALLOWED_DOMAINS | frozenset({"ASR"})

ALLOWED_UNITS = frozenset({
    "₹ Cr", "%", "count", "₹ L", "index", "min", "hours", "days",
    "per hr", "FTE", "score", "₹", "per 1k", "₹ Cr/day", "ratio",
})

ALLOWED_MODULES = frozenset({
    "executive", "forecast", "risk", "fraud", "office", "refund",
    "citizen", "asr", "cases", "copilot",
})

ALLOWED_DIMENSIONS = frozenset({
    "fy", "quarter", "month", "year", "date", "geoLevel", "geoKey",
    "division", "district", "sro", "article", "urbanRural",
    "propertyType", "documentType", "serviceType", "ageBucket", "officer",
    "slot", "gender", "ageGroup", "landType", "block", "municipality",
    "valueRange", "auditYear", "inspectionTeam", "defaceStatus", "dataField",
    "channel", "riskBand", "riskReason", "reviewStatus", "journeyStage",
    "refundStage", "refundReason", "entityType", "investigationStatus",
    "system", "qualityDimension", "zone", "network", "entity",
})

ALLOWED_VISUALS = frozenset({
    "identity", "hero", "status", "target", "trend", "comparison",
    "related", "narrative", "actions", "export", "freshness",
    "geography", "breakdown", "drivers", "exceptions", "evidence",
    "lineage", "distribution",
    "kpi", "area", "line", "bar", "choropleth", "table", "network",
    "funnel", "pareto", "scatter", "histogram",
    "waterfall", "mix", "heatmap", "sparkline", "treemap", "stacked",
    "boxplot", "simulation",
    "ranked_bar", "bullet", "donut", "range_bar", "matrix_heatmap",
    "node_link", "timeline", "diverging_bar", "sankey",
})

ALLOWED_DRILL = frozenset({
    "state", "division", "district", "sro", "entity", "transaction",
    "article", "case", "network", "relationship", "evidence",
    "journey", "journeyStage", "refundStage", "zone", "micro_market",
    "property", "comparable", "month", "slot", "ageBucket", "serviceType",
    "riskBand", "channel", "session", "system", "qualityDimension", "defaceStatus",
})

DIRECTION_OVERRIDE: dict[str, str] = {
    "REV-04": "context",
    "REV-09": "lower_is_better",
    "SRV-04": "lower_is_better",
    "SRV-05": "lower_is_better",
    "SRV-07": "lower_is_better",
    "SRV-09": "lower_is_better",
    "SRV-11": "lower_is_better",
    "SYS-02": "lower_is_better",
    "SYS-03": "lower_is_better",
    "SYS-04": "lower_is_better",
    "SYS-05": "lower_is_better",
    "DQA-04": "lower_is_better",
    "DQA-07": "lower_is_better",
    "CIT-05": "lower_is_better",
    "CIT-06": "lower_is_better",
    "CIT-07": "lower_is_better",
    "RSK-08": "lower_is_better",
    "CAP-03": "lower_is_better",
    "CAP-05": "lower_is_better",
    "PAY-03": "lower_is_better",
    "PAY-05": "lower_is_better",
}

# Field / display names → canonical catalog IDs. Not new metrics.
# semantic_gap=True means the dashboard number is in the same family, not the same formula.
FIELD_ALIASES: dict[str, dict] = {
    "Revenue Gap": {"canonical": "REV-08", "semantic_gap": False, "source": "frontend/src/lib/drillLinks.js"},
    "net_revenue_cr": {"canonical": "REV-06", "semantic_gap": False, "source": "analytics.KPI_CODES"},
    "achievement": {"canonical": "REV-08", "semantic_gap": False, "source": "analytics.KPI_CODES"},
    "registrations": {"canonical": "REG-01", "semantic_gap": False, "source": "analytics.KPI_CODES"},
    "online_share": {"canonical": "SRV-10", "semantic_gap": False, "source": "analytics.KPI_CODES"},
    "sla_compliance": {"canonical": "SRV-03", "semantic_gap": False, "source": "analytics.KPI_CODES"},
    "pendency": {"canonical": "PEN-01", "semantic_gap": False, "source": "analytics.KPI_CODES"},
    "risk_index": {"canonical": "RSK-03", "semantic_gap": False, "source": "analytics.KPI_CODES"},
    "availability": {"canonical": "SYS-01", "semantic_gap": False, "source": "analytics.KPI_CODES"},
    "revenue_ytd": {"canonical": "REV-06", "semantic_gap": False, "source": "Forecast.js"},
    "fy_forecast": {"canonical": "REV-10", "semantic_gap": True, "source": "Forecast.js", "notes": "FY forecast vs catalog run-rate projection."},
    "expected_gap": {"canonical": "REV-09", "semantic_gap": False, "source": "Forecast.js"},
    "target_probability": {"canonical": "REV-08", "semantic_gap": True, "source": "Forecast.js", "notes": "Probability card in achievement family; not a catalog probability KPI."},
    "screened": {"canonical": "RSK-01", "semantic_gap": True, "source": "Risk.js", "notes": "UI is screened volume; catalog is UV flag count."},
    "high_risk_cases": {"canonical": "RSK-04", "semantic_gap": False, "source": "Risk.js"},
    "queue": {"canonical": "RSK-04", "semantic_gap": True, "source": "Risk.js", "notes": "Review queue length, not score>=80 count."},
    "reviewable_exposure_cr": {"canonical": "RSK-02", "semantic_gap": False, "source": "Risk.js"},
    "high_risk_precision": {"canonical": "RSK-05", "semantic_gap": False, "source": "Risk.js"},
    "avg_review_days": {"canonical": "RSK-09", "semantic_gap": False, "source": "Risk.js"},
    "false_positive_rate": {"canonical": "RSK-08", "semantic_gap": False, "source": "Risk.js"},
    "confirmed_cases": {"canonical": "RSK-06", "semantic_gap": False, "source": "Risk.js"},
    "active_leads": {"canonical": "NW-01", "semantic_gap": False, "source": "Fraud.js"},
    "critical": {"canonical": "NW-02", "semantic_gap": False, "source": "Fraud.js"},
    "cross_district": {"canonical": "NW-05", "semantic_gap": True, "source": "Fraud.js", "notes": "Cross-district count vs catalog shared-ID clusters. Overlay does not replace NW-05."},
    "exposure_cr": {"canonical": "NW-07", "semantic_gap": False, "source": "Fraud.js"},
    "parties_connected": {"canonical": "NW-03", "semantic_gap": True, "source": "Fraud.js", "notes": "Party count vs catalog Count(watchlist). Overlay does not replace NW-03."},
    "properties_connected": {"canonical": "NW-03", "semantic_gap": True, "source": "Fraud.js", "notes": "Parties and properties share NW-03 until pdf-dict-v2. Overlay does not replace NW-03."},
    "conversion_rate": {"canonical": "NW-08", "semantic_gap": True, "source": "Fraud.js", "notes": "Lead conversion % vs catalog referrals open."},
    "false_network_rate": {"canonical": "NW-06", "semantic_gap": True, "source": "Fraud.js", "notes": "False-network % vs catalog round-trip flags. Overlay does not replace NW-06."},
    "total_sros": {"canonical": "CAP-07", "semantic_gap": True, "source": "Office.js", "notes": "Office count vs catalog office score 0-100."},
    "avg_wait_min": {"canonical": "SRV-04", "semantic_gap": False, "source": "Office.js"},
    "capacity_utilisation": {"canonical": "CAP-02", "semantic_gap": False, "source": "Office.js"},
    "first_time_right": {"canonical": "SRV-02", "semantic_gap": False, "source": "Office.js"},
    "completion_rate": {"canonical": "SRV-01", "semantic_gap": True, "source": "Office.js/Citizen.js", "notes": "UI is a rate; catalog SRV-01 is completed-service count."},
    "backlog": {"canonical": "PEN-01", "semantic_gap": False, "source": "Office.js"},
    "overloaded_offices": {"canonical": "CAP-06", "semantic_gap": True, "source": "Office.js", "notes": "Office count vs catalog peak-load index."},
    "no_show_rate": {"canonical": "SRV-07", "semantic_gap": False, "source": "Office.js"},
    "pending_cases": {"canonical": "PEN-07", "semantic_gap": False, "source": "Refund.js"},
    "pending_amount_cr": {"canonical": "PEN-07", "semantic_gap": True, "source": "Refund.js", "notes": "Amount vs catalog refund case count."},
    "approved_unpaid_cr": {"canonical": "PEN-07", "semantic_gap": True, "source": "Refund.js"},
    "register": {"canonical": "PEN-07", "semantic_gap": True, "source": "Refund.js"},
    "over_90_days": {"canonical": "PEN-08", "semantic_gap": False, "source": "Refund.js"},
    "avg_disposal_days": {"canonical": "PEN-04", "semantic_gap": True, "source": "Refund.js", "notes": "Refund disposal vs catalog average age of all open pendency."},
    "breach_rate": {"canonical": "PEN-10", "semantic_gap": False, "source": "Refund.js"},
    "journey_starts": {"canonical": "REG-08", "semantic_gap": False, "source": "Citizen.js"},
    "abandonment_rate": {"canonical": "CIT-05", "semantic_gap": False, "source": "Citizen.js"},
    "avg_journey_days": {"canonical": "SRV-11", "semantic_gap": True, "source": "Citizen.js", "notes": "UI days vs catalog hours."},
    "digital_completion": {"canonical": "SRV-10", "semantic_gap": False, "source": "Citizen.js"},
    "effort_index": {"canonical": "CIT-06", "semantic_gap": True, "source": "Citizen.js", "notes": "Effort index (1–5) vs catalog appointment friction %. Overlay does not replace CIT-06."},
    "csat": {"canonical": "CIT-03", "semantic_gap": False, "source": "Citizen.js"},
    "statewide_csat": {"canonical": "CIT-03", "semantic_gap": False, "source": "PublicPortal.js", "notes": "Public panel not yet wired to /metrics."},
    "total_zones": {"canonical": "AREA-04", "semantic_gap": True, "source": "Asr.js"},
    "zonecount": {"canonical": "AREA-04", "semantic_gap": True, "source": "Asr.js"},
    "avg_appreciation": {"canonical": "AREA-04", "semantic_gap": True, "source": "Asr.js", "notes": "Appreciation % vs catalog micro-market count."},
    "avg_divergence": {"canonical": "ZONE-02", "semantic_gap": True, "source": "Asr.js"},
    "revise_up": {"canonical": "ZONE-02", "semantic_gap": True, "source": "Asr.js", "notes": "Action count vs catalog zone-evidence ratio."},
    "revise_down": {"canonical": "PEER-03", "semantic_gap": True, "source": "Asr.js", "notes": "Revise-down count vs catalog peer coverage ratio. Overlay does not replace PEER-03."},
    "avg_confidence": {"canonical": "PEER-03", "semantic_gap": True, "source": "Asr.js", "notes": "Model confidence % vs catalog valid_peer_groups / properties. Overlay does not replace PEER-03."},
    "total_transactions": {"canonical": "REG-01", "semantic_gap": False, "source": "Asr.js"},
}

# Explicit same-ID / different-meaning records. Do not silently pick a formula.
COLLISIONS: list[dict] = [
    {
        "id": "REV-07",
        "status": "governed_conflict",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Prior Year Net", "unit": "₹ Cr", "formula": "Net revenue prior FY"},
            {"source": "backend/mis.py KPI_ITEMS", "meaning": "Revenue viz-a-viz years (comparison view)", "unit": "₹ Cr", "formula": "prior FY net from registration_facts"},
        ],
        "evidence": "MIS values['REV-07'] is prior-FY rupees (`_cr(fy_rev.get(prior_fy))`), matching catalog scalar. MIS title/objective describe a multi-year *view* (`revenue_by_fy`).",
        "canonical_decision": "Retain catalog Prior Year Net as REV-07. MIS series is a related view, not a second ID.",
        "migration_decision": "none_until_pdf-dict-v2",
        "new_id_required": False,
    },
    {
        "id": "PAY-01",
        "status": "governed_conflict",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Challans Generated", "unit": "count", "formula": "Count(challans)"},
            {"source": "backend/mis.py", "meaning": "Challan vs defaced (amount)", "unit": "₹ Cr", "formula": "_cr(challan)"},
            {"source": "backend/certify.py snapshot", "meaning": "1200.0 (count-like)", "unit": "count-or-unspecified", "formula": "constant 1200.0"},
        ],
        "evidence": "Catalog unit is count; MIS computes crore; certify freeze stores 1200. Same ID, different unit.",
        "canonical_decision": "Retain catalog Challans Generated (count) as PAY-01. MIS amount remains a related display (`challan_cr`) until pdf-dict-v2.",
        "migration_decision": "keep_id; document_unit_split; do_not_rename",
        "new_id_required": True,
        "proposed_future_id": "PAY-06 (not allocated — requires dictionary bump)",
    },
    {
        "id": "PAY-04",
        "status": "governed_conflict",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Bank Receipts", "unit": "₹ Cr", "formula": "Sum(bank_received)"},
            {"source": "backend/mis.py KPI_ITEMS", "meaning": "Duty paid vs bank vs defacement (3-way recon)", "unit": "₹ Cr", "formula": "_cr(bank) — bank receipts, not the recon gap"},
        ],
        "evidence": "MIS *value* for PAY-04 is bank receipts (matches catalog). MIS *title* describes 3-way recon, which catalog assigns to PAY-05.",
        "canonical_decision": "Retain catalog Bank Receipts as PAY-04. Recon gap stays PAY-05. MIS title is a label error, not a new metric.",
        "migration_decision": "relabel_mis_title_later; keep_ids",
        "new_id_required": False,
    },
    {
        "id": "RSK-01",
        "status": "governed_conflict",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Suspected UV Count", "unit": "count"},
            {"source": "backend/mis.py KPI_ITEMS", "meaning": "Count and value of suspected UV", "unit": "count (title claims both)"},
        ],
        "evidence": "MIS values['RSK-01']=uv_n (count) and RSK-02=uv_exposure. Title compounds two measures.",
        "canonical_decision": "Retain catalog count as RSK-01; value is RSK-02.",
        "migration_decision": "keep_ids; mis_title_is_compound_label",
        "new_id_required": False,
    },
    {
        "id": "REG-17",
        "status": "governed_conflict",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "High-Value Count", "unit": "count"},
            {"source": "backend/mis.py KPI_ITEMS", "meaning": "Count and value above threshold", "unit": "count (title claims both)"},
        ],
        "evidence": "Value already has REG-18.",
        "canonical_decision": "Retain catalog count as REG-17; consideration is REG-18.",
        "migration_decision": "keep_ids",
        "new_id_required": False,
    },
    {
        "id": "REG-05",
        "status": "governed_conflict",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Urban Share of registrations", "unit": "%"},
            {"source": "backend/mis.py KPI_ITEMS", "meaning": "Revenue and registrations (urban/rural)", "unit": "%"},
        ],
        "evidence": "MIS values['REG-05'] is urban_regs share (matches catalog). Title mentions revenue as well; related fields hold urban/rural revenue.",
        "canonical_decision": "Retain catalog Urban Share as REG-05. Rural share is REG-06. Revenue split is related, not this ID.",
        "migration_decision": "keep_ids",
        "new_id_required": False,
    },
    {
        "id": "PEAK-01",
        "status": "governed_conflict",
        "senses": [
            {"source": "backend/metric_registry.py EXTRA_CATALOG", "meaning": "Seasonal Peak Index", "unit": "index", "formula": "peak_month_volume / avg_month_volume"},
            {"source": "backend/mis.py", "meaning": "Peak periods", "unit": "count", "formula": "max(monthly registration count)"},
        ],
        "evidence": "Experimental MIS-only ID. Extra catalog describes an index; MIS computes a count.",
        "canonical_decision": "Keep PEAK-01 as experimental MIS extension. Canonical *declared* formula is the index; MIS count is a related series until the extra catalog is versioned.",
        "migration_decision": "experimental; no catalog rename",
        "new_id_required": False,
    },
    {
        "id": "PEN-07",
        "status": "semantic_gap",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Refund Pendency count", "unit": "count"},
            {"source": "frontend Refund.js", "meaning": "pending_cases, pending_amount_cr, approved_unpaid_cr, register", "unit": "count and ₹ Cr"},
        ],
        "evidence": "Four UI cards share PEN-07.",
        "canonical_decision": "PEN-07 remains refund case count. Amount cards are nearest-family aliases with semantic_gap.",
        "migration_decision": "dedicated amount ID only in pdf-dict-v2",
        "new_id_required": True,
        "proposed_future_id": "not allocated",
    },
    {
        "id": "ZONE-02",
        "status": "semantic_gap",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Zones with Evidence (ratio)"},
            {"source": "frontend Asr.js", "meaning": "avg_divergence % and revise_up count"},
        ],
        "evidence": "ASR dashboard maps two different visuals onto ZONE-02.",
        "canonical_decision": "Retain catalog ratio. Dashboard bindings are nearest-family aliases.",
        "migration_decision": "pdf-dict-v2 for divergence / revise-up if product requires distinct IDs",
        "new_id_required": True,
        "proposed_future_id": "not allocated",
    },
    {
        "id": "SRV-01",
        "status": "semantic_gap",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Services Completed (count)"},
            {"source": "Office.js / Citizen.js completion_rate", "meaning": "Completion rate (%)"},
        ],
        "canonical_decision": "Retain catalog count. completion_rate is a nearest alias with semantic_gap.",
        "migration_decision": "do_not_rename SRV-01; do not treat UI % as catalog formula",
        "new_id_required": False,
    },
    {
        "id": "CAP-07",
        "status": "semantic_gap",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Office Score 0-100"},
            {"source": "Office.js total_sros", "meaning": "Active SRO count"},
        ],
        "canonical_decision": "Retain catalog office score. total_sros is a nearest alias with semantic_gap (not an office-count KPI in the PDF dictionary).",
        "migration_decision": "pdf-dict-v2 if a dedicated SRO-count ID is required",
        "new_id_required": True,
        "proposed_future_id": "not allocated",
    },
    {
        "id": "CIT-06",
        "status": "semantic_gap",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Appointment Friction", "unit": "%", "formula": "reschedule+fail / booked * 100"},
            {"source": "frontend Citizen.js effort_index", "meaning": "Citizen Effort Index", "unit": "score 1–5"},
        ],
        "evidence": "Certify freeze is 14.0 (%). Dashboard effort_index is a 1–5 score. Metric overlay_from_citizen does not write CIT-06.",
        "canonical_decision": "Retain catalog appointment friction %. effort_index stays a nearest-family alias with semantic_gap.",
        "migration_decision": "do_not_rename; pdf-dict-v2 if a dedicated effort-index ID is required",
        "new_id_required": True,
        "proposed_future_id": "not allocated",
    },
    {
        "id": "PEER-03",
        "status": "semantic_gap",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Peer Coverage", "unit": "ratio", "formula": "valid_peer_groups / properties"},
            {"source": "frontend Asr.js revise_down / avg_confidence", "meaning": "Revise-down count and model confidence %"},
        ],
        "evidence": "Certify freeze is 0.68. Seed has no valid_peer_groups field. overlay_from_zones writes ZONE-02 / AREA-04 only.",
        "canonical_decision": "Retain catalog peer-coverage ratio. Dashboard cards stay nearest-family aliases with semantic_gap.",
        "migration_decision": "do_not_rename; do not invent valid_peer_groups",
        "new_id_required": True,
        "proposed_future_id": "not allocated",
    },
    {
        "id": "NW-03",
        "status": "semantic_gap",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Entities Watched", "unit": "count", "formula": "Count(watchlist)"},
            {"source": "frontend Fraud.js parties_connected / properties_connected", "meaning": "Graph party and property node counts"},
        ],
        "evidence": "Two dashboard cards share NW-03. Certify freeze is 24. overlay_from_networks does not write NW-03.",
        "canonical_decision": "Retain catalog watchlist count. Party/property cards stay aliases until pdf-dict-v2.",
        "migration_decision": "do_not_rename; split party vs property IDs only in pdf-dict-v2",
        "new_id_required": True,
        "proposed_future_id": "not allocated",
    },
    {
        "id": "NW-05",
        "status": "semantic_gap",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Shared-ID Clusters", "unit": "count", "formula": "Count(shared id clusters)"},
            {"source": "frontend Fraud.js cross_district", "meaning": "Cross-district entity count"},
        ],
        "evidence": "Certify freeze is 7. Overlay does not map cross_district onto NW-05.",
        "canonical_decision": "Retain catalog shared-ID cluster count. cross_district stays a nearest-family alias with semantic_gap.",
        "migration_decision": "do_not_rename",
        "new_id_required": False,
    },
    {
        "id": "NW-06",
        "status": "semantic_gap",
        "senses": [
            {"source": "backend/metrics.py", "meaning": "Round-Trip Flags", "unit": "count", "formula": "Count(cyclical patterns)"},
            {"source": "frontend Fraud.js false_network_rate", "meaning": "False-network rate (%)"},
        ],
        "evidence": "Certify freeze is 3 (count). Dashboard is a percentage. overlay_from_networks does not write NW-06.",
        "canonical_decision": "Retain catalog round-trip flag count. false_network_rate stays a nearest-family alias with semantic_gap.",
        "migration_decision": "do_not_rename; do not coerce % onto count",
        "new_id_required": False,
    },
]

# Metric-page overlays must keep certify/catalog values for these IDs (dashboard aliases have semantic_gap).
OVERLAY_HOLD_IDS = frozenset({"CIT-06", "PEER-03", "NW-03", "NW-05", "NW-06"})


def retain_overlay_hold_ids(out: dict, snap: dict | None) -> dict:
    """Restore certify/catalog values that dashboard aliases must not replace."""
    base = snap or {}
    for mid in OVERLAY_HOLD_IDS:
        if mid in base:
            out[mid] = base[mid]
        else:
            out.pop(mid, None)
    return out


def collision_for(metric_id: str) -> dict | None:
    return next((c for c in COLLISIONS if c["id"] == metric_id), None)


def collision_tile_meta(metric_id: str) -> dict:
    """Fields for workspace/MIS tiles. Does not rename the ID."""
    row = collision_for(metric_id)
    if not row:
        return {}
    mig = row.get("migration_decision") or ""
    return {
        "collision_status": row["status"],
        "collision_migration": mig,
        "do_not_rename": any(
            token in mig
            for token in ("do_not_rename", "keep_id", "keep_ids", "no catalog rename", "none_until")
        ),
    }

PRIMARY_WORKSPACE: dict[str, int] = {
    # Lowest workspace id that lists the metric in certify.WORKSPACES
    "REV-06": 1, "REV-08": 1, "REG-01": 1, "SRV-10": 1, "PEN-01": 1, "RSK-03": 1, "SYS-01": 1, "DQA-03": 1,
}


def family_for(metric_id: str) -> str:
    if metric_id.startswith("ZONE") or metric_id.startswith("PEER") or metric_id.startswith("AREA"):
        return "ASR"
    pre = metric_id.split("-")[0]
    if pre in FAMILIES:
        return FAMILIES[pre].get("parent") or pre
    return pre


def domain_for(metric_id: str) -> str:
    return metric_id.split("-")[0]
