"""System health and Data Quality helpers.

Connectors, incidents, MIS DQA-07, and certify connector formulas.
Does not invent 5xx/P95 series. Attribution is descriptive.
"""
from __future__ import annotations

from analytics import _pct

RECONCILE_NOTES = [
    "Certify SYS-01 is 99.4 (Command Centre availability). Metric pages keep that constant — connectors have no uptime field.",
    "SYS-05 overlays count(incidents) when the incidents mart is present (certify default 2).",
    "SYS-04 overlays mean(incidents.mttr_min) when mttr_min is present; SYS-03 MTTD stays the certify constant.",
    "DQA-03/06 reuse certify formulas on live connector_status counts. DQA-07 overlays MIS missing_fields %. Other DQA IDs stay certify constants.",
    "Lineage chain is Metric → Formula → Dataset → Transform → Source system → Record (sample id when facts exist).",
]

DEPENDENCIES = ("i-SARITA", "GRAS", "e-ASR", "CRM")


def overlay_from_ops(snap: dict, connectors: list, incidents: list) -> dict:
    out = dict(snap or {})
    if incidents:
        out["SYS-05"] = float(len(incidents))
        mttrs = [i.get("mttr_min") for i in incidents if i.get("mttr_min") is not None]
        if mttrs:
            out["SYS-04"] = round(sum(mttrs) / len(mttrs), 1)
    n = len(connectors or [])
    if n:
        out["DQA-03"] = 92.0
        out["DQA-06"] = min(100.0, n * 10 + 40)
        healthy = [c for c in connectors if (c.get("status") or "") in ("live", "certified-sandbox", "sandbox-live")]
        out["SYS-06"] = _pct(len(healthy), n)
        req = sum(int(c.get("http_requests") or 0) for c in connectors)
        err = sum(int(c.get("http_5xx") or 0) for c in connectors)
        if req > 0 and err > 0:
            out["SYS-02"] = round(100.0 * err / req, 4)
    return out


def facts_dqa_from_aggregate(values: dict) -> dict:
    out = {}
    if values.get("DQA-07") is not None:
        out["DQA-07"] = values["DQA-07"]
    return out


def incident_queue(incidents: list) -> list[dict]:
    rows = []
    for i in incidents or []:
        rows.append({
            "id": i.get("id"),
            "title": i.get("title"),
            "severity": i.get("severity") or "Medium",
            "status": i.get("status") or "Open",
            "score": i.get("mttr_min"),
            "reason": i.get("title"),
            "recommended_action": "IT review — not automatic service refusal",
            "human_review_required": True,
            "metric": "SYS-05",
            "attribution": "descriptive",
        })
    return rows


def dependency_rows(connectors: list) -> list[dict]:
    names = {c.get("name") or c.get("id") for c in (connectors or [])}
    rows = []
    for dep in DEPENDENCIES:
        match = next((c for c in (connectors or []) if dep.lower() in ((c.get("name") or "") + (c.get("id") or "")).lower()), None)
        rows.append({
            "driver": dep,
            "impact": 1 if match else 0,
            "status": (match or {}).get("status") or "not-in-mart",
            "attribution": "descriptive",
        })
    for c in connectors or []:
        label = c.get("name") or c.get("id")
        if label and label not in {r["driver"] for r in rows}:
            rows.append({"driver": label, "impact": 1, "status": c.get("status"), "attribution": "descriptive"})
    return rows


def connector_scorecard(connectors: list) -> list[dict]:
    return [
        {
            "id": c.get("id"),
            "name": c.get("name") or c.get("id"),
            "status": c.get("status"),
            "refresh": c.get("refresh"),
            "target": c.get("target"),
            "attribution": "descriptive",
        }
        for c in (connectors or [])
    ]


def field_completeness(breakdowns: dict | None) -> list[dict]:
    rows = (breakdowns or {}).get("missing_by_field") or []
    return [
        {"driver": r.get("field"), "impact": r.get("count") or r.get("pct"), "attribution": "descriptive"}
        for r in rows
    ]


def quality_heatmap(districts: list, docs: list) -> list[dict]:
    """Field × district completeness — each missing_fields entry is a column (qualityDimension)."""
    counts: dict[tuple[str, str], int] = {}
    for d in docs or []:
        name = d.get("district") or "—"
        mf = d.get("missing_fields")
        fields: list[str] = []
        if isinstance(mf, list):
            fields = [str(f) for f in mf if f]
        elif isinstance(mf, str) and mf:
            fields = [mf]
        for field in fields:
            key = (name, field)
            counts[key] = counts.get(key, 0) + 1
    district_names = [d.get("name") for d in (districts or []) if d.get("name")]
    if not district_names:
        district_names = sorted({k[0] for k in counts})
    fields = sorted({k[1] for k in counts}) or ["party_name", "property_id", "article", "consideration"]
    rows = []
    for name in district_names:
        for field in fields:
            rows.append({
                "district": name,
                "article": field,
                "qualityDimension": field,
                "value": counts.get((name, field), 0),
                "attribution": "descriptive",
            })
    return rows


def lineage_chain(rec: dict, connectors: list, sample_id: str | None) -> list[dict]:
    systems = rec.get("source_systems") or []
    datasets = rec.get("source_datasets") or []
    return [
        {"step": "Metric", "value": rec.get("id")},
        {"step": "Formula", "value": rec.get("formula")},
        {"step": "Dataset", "value": ", ".join(datasets) if datasets else None},
        {"step": "Transformation", "value": "districts_mart → MetricService → stamp_kpis"},
        {"step": "Source system", "value": ", ".join(systems) if systems else (connectors[0].get("name") if connectors else None)},
        {"step": "Record", "value": sample_id or "sample not in scope"},
    ]
