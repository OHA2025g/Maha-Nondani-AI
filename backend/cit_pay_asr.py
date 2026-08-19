"""Citizen / Payment / ASR helpers.

Numbers come from citizen_journey, districts.grievances, registration_facts
(MIS `_aggregate` PAY-02/04/05 only), and asr_zones. Attribution is descriptive.
ASR simulation reuses analytics.asr_simulate. Do not overlay PAY-01 from MIS ₹ Cr.
"""
from __future__ import annotations

from config.kpi_governance import retain_overlay_hold_ids

RECONCILE_NOTES = [
    "Citizen.js abandonment_rate is 100 - funnel completion; catalog CIT-05 is the same rate. Metric pages overlay that funnel rate when the journey doc exists.",
    "Citizen.js csat is a hardcoded 4.1; certify CIT-03 is 3.8. Metric pages overlay mean(csat_trend) from citizen_journey when present.",
    "Catalog CIT-06 is appointment friction %; Citizen.js effort_index is a 1–5 score (semantic_gap). Overlay does not replace CIT-06.",
    "CIT-04 NPS: Citizen.js 32 vs certify 42 vs wave /citizen/nps sample series. Overlay does not invent a third NPS.",
    "MIS PAY-01 is _cr(challan) (₹ Cr); catalog PAY-01 is Count(challans). Metric pages overlay count(registration_facts) on PAY-01. pdf-dict-v2 PAY-06 overlays the MIS amount.",
    "PAY-02/04/05 overlay from MIS facts (defacement rate, bank receipts Cr, challan-bank gap). PAY-03 stays the certify constant (no unmatched field).",
    "ZONE-02 overlays zones_with comparable_count>0 / zones. PEER-03 stays certify 0.68 (no valid_peer_groups field). AREA-04 overlays count(asr_zones) vs certify 48.",
    "ASR simulate reuses analytics.asr_simulate: new_asr = current * (1 + pct/100); revenue_impact = txns * delta * 0.06 / 100000. Advisory only.",
]

PAY_FACTS_IDS = ("PAY-02", "PAY-04", "PAY-05")

GRIEVANCE_THEMES = (
    ("Appointment slots", 412, -0.42),
    ("Document rejection", 288, -0.55),
    ("Payment failure", 176, -0.61),
    ("Queue wait", 154, -0.38),
    ("Language / guidance", 97, -0.21),
)

GRIEVANCE_LIFECYCLE = (
    ("Logged", 1200),
    ("Assigned", 980),
    ("In Progress", 640),
    ("Resolved", 510),
    ("Closed", 480),
)


def overlay_from_citizen(snap: dict, journey: dict | None, districts: list | None) -> dict:
    out = dict(snap or {})
    ds = districts or []
    if ds:
        out["CIT-01"] = float(sum(d.get("grievances") or 0 for d in ds))
    funnel = (journey or {}).get("funnel") or []
    if len(funnel) >= 2:
        start = funnel[0].get("count") or 0
        end = funnel[-1].get("count") or 0
        if start:
            out["CIT-05"] = round(100 - (end / start) * 100, 1)
    csat_trend = (journey or {}).get("csat_trend") or []
    if csat_trend:
        vals = [x.get("csat") for x in csat_trend if x.get("csat") is not None]
        if vals:
            out["CIT-03"] = round(sum(vals) / len(vals), 2)
    # Do not overlay CIT-06 from effort_index or appointment counts.
    return retain_overlay_hold_ids(out, snap)


def facts_pay_from_aggregate(values: dict) -> dict:
    """Defacement rate / bank / 3-way gap only. Never overlays PAY-01 from ₹ Cr.

    MIS values['PAY-01'] is challan amount (₹ Cr); that amount is PAY-06 when allocated.
    """
    out = {}
    for mid in PAY_FACTS_IDS:
        if values.get(mid) is not None:
            out[mid] = values[mid]
    if values.get("PAY-01") is not None:
        out["PAY-06"] = values["PAY-01"]
    return out


def overlay_from_zones(snap: dict, zones: list) -> dict:
    out = dict(snap or {})
    rows = zones or []
    if not rows:
        return out
    n = len(rows)
    with_comps = [z for z in rows if (z.get("comparable_count") or 0) > 0]
    out["ZONE-02"] = round(len(with_comps) / n, 2)
    out["AREA-04"] = float(n)
    # Do not overlay PEER-03 from revise_down / avg_confidence (no valid_peer_groups).
    return retain_overlay_hold_ids(out, snap)


def journey_funnel(journey: dict | None) -> list[dict]:
    return [
        {"stage": r.get("stage"), "count": r.get("count") or 0, "attribution": "descriptive"}
        for r in ((journey or {}).get("funnel") or [])
    ]


def friction_heatmap(journey: dict | None) -> list[dict]:
    rows = []
    for f in (journey or {}).get("frictions") or []:
        rows.append({
            "district": f.get("stage"),
            "article": f.get("issue"),
            "value": f.get("value") or 0,
            "attribution": "descriptive",
        })
    return rows


def call_driver_rows(journey: dict | None) -> list[dict]:
    return [
        {"driver": r.get("driver"), "impact": r.get("calls") or 0, "attribution": "descriptive"}
        for r in ((journey or {}).get("call_drivers") or [])
    ]


def csat_series(journey: dict | None) -> list[dict]:
    return [
        {"period": r.get("month"), "value": r.get("csat"), "attribution": "descriptive"}
        for r in ((journey or {}).get("csat_trend") or [])
        if r.get("month")
    ]


def stage_conversion(journey: dict | None) -> list[dict]:
    funnel = (journey or {}).get("funnel") or []
    rows = []
    for i, step in enumerate(funnel):
        prev = funnel[i - 1]["count"] if i else step.get("count") or 0
        cur = step.get("count") or 0
        conv = round(100 * cur / prev, 1) if prev else None
        rows.append({
            "stage": step.get("stage"),
            "count": cur,
            "conversion_pct": conv,
            "drop_pct": round(100 - conv, 1) if conv is not None and i else 0,
            "attribution": "descriptive",
        })
    return rows


def language_rows(journey: dict | None) -> list[dict]:
    return [
        {"driver": r.get("lang"), "impact": r.get("share"), "attribution": "descriptive"}
        for r in ((journey or {}).get("languages") or [])
    ]


def payment_chain_funnel(related: dict | None) -> list[dict]:
    """Challan → Bank → Defacement process model from MIS recon amounts (₹ Cr)."""
    recon = (related or {}).get("recon") or {}
    return [
        {"stage": "Challan", "count": recon.get("challan"), "attribution": "descriptive"},
        {"stage": "Bank / treasury", "count": recon.get("bank"), "attribution": "descriptive"},
        {"stage": "Defacement", "count": recon.get("defaced"), "attribution": "descriptive"},
        {"stage": "3-way gap", "count": recon.get("gap"), "attribution": "descriptive"},
    ]


def channel_mix(docs: list) -> list[dict]:
    online = len([d for d in (docs or []) if d.get("online")])
    office = len(docs or []) - online
    return [
        {"driver": "Online", "impact": online, "attribution": "descriptive"},
        {"driver": "Office", "impact": office, "attribution": "descriptive"},
    ]


def paid_not_defaced_queue(docs: list, *, metric_id: str) -> list[dict]:
    rows = []
    for d in docs or []:
        if d.get("deface_status") == "Full":
            continue
        bank = d.get("bank_received") or 0
        if bank <= 0 and (d.get("deface_status") or "None") == "None":
            kind = "unmatched"
        else:
            kind = "paid-not-defaced"
        rows.append({
            "id": d.get("id"),
            "title": kind,
            "district": d.get("district"),
            "sro": d.get("sro_code") or d.get("sro"),
            "status": d.get("deface_status") or "None",
            "severity": "High" if kind == "unmatched" else "Medium",
            "reason": kind,
            "recommended_action": "Treasury review — not automatic refusal",
            "human_review_required": True,
            "metric": metric_id,
            "attribution": "descriptive",
        })
    return rows[:80]


def asr_price_histogram(zones: list) -> list[dict]:
    vals = [z.get("current_asr") for z in (zones or []) if z.get("current_asr") is not None]
    if not vals:
        return []
    mx = max(vals) or 1
    edges = [mx * i / 5 for i in range(6)]
    hist = [0] * 5
    for v in vals:
        idx = min(int(v / mx * 5), 4) if mx else 0
        hist[idx] += 1
    return [{"bucket": f"{int(edges[i])}-{int(edges[i+1])}", "count": hist[i], "attribution": "descriptive"} for i in range(5)]


def asr_confidence_histogram(zones: list) -> list[dict]:
    hist = [0] * 10
    for z in zones or []:
        c = z.get("confidence") or 0
        hist[min(int(float(c) // 10), 9)] += 1
    return [{"bucket": f"{i * 10}-{i * 10 + 10}", "count": hist[i], "attribution": "descriptive"} for i in range(10)]


def grievance_queue(*, metric_id: str) -> list[dict]:
    """Same theme counts as wave /citizen/grievances — not a live CRM."""
    rows = []
    for theme, count, sent in GRIEVANCE_THEMES:
        rows.append({
            "id": theme,
            "title": theme,
            "district": None,
            "stage": "Logged",
            "status": "Open",
            "severity": "High" if count >= 200 else "Medium",
            "score": count,
            "reason": theme,
            "remaining_sla": None,
            "owner": None,
            "recommended_action": "Officer review — service improvement, not automatic refusal",
            "human_review_required": True,
            "metric": metric_id,
            "attribution": "descriptive",
        })
    return rows


def grievance_lifecycle() -> list[dict]:
    return [{"stage": s, "count": c, "attribution": "descriptive"} for s, c in GRIEVANCE_LIFECYCLE]


def recon_waterfall(related: dict | None) -> list[dict]:
    recon = (related or {}).get("recon") or {}
    if not recon:
        return []
    rows = []
    if recon.get("challan") is not None:
        rows.append({"step": "Challan", "value": recon["challan"], "kind": "total", "attribution": "descriptive"})
    if recon.get("defaced") is not None:
        rows.append({"step": "Defaced", "value": recon["defaced"], "kind": "sub", "attribution": "descriptive"})
    if recon.get("bank") is not None:
        rows.append({"step": "Bank receipts", "value": recon["bank"], "kind": "sub", "attribution": "descriptive"})
    if recon.get("gap") is not None:
        rows.append({"step": "3-way gap", "value": recon["gap"], "kind": "total", "attribution": "descriptive"})
    return rows


def pay_count_from_facts(docs: list) -> float | None:
    if not docs:
        return None
    return float(len(docs))


def asr_scatter(zones: list) -> list[dict]:
    return [
        {
            "zone": z.get("zone_code"),
            "asr": z.get("current_asr"),
            "market": z.get("market_rate"),
            "divergence": z.get("divergence_pct"),
            "transactions": z.get("transactions"),
            "name": z.get("zone_code"),
            "value": z.get("divergence_pct"),
            "attribution": "descriptive",
        }
        for z in (zones or [])
    ]


def zone_rows(zones: list) -> list[dict]:
    rows = []
    for z in zones or []:
        rows.append({
            "name": z.get("zone_code"),
            "id": z.get("zone_code"),
            "district": z.get("district"),
            "value": z.get("divergence_pct"),
            "asr": z.get("current_asr"),
            "market": z.get("market_rate"),
            "comparables": z.get("comparable_count"),
            "recommendation": z.get("recommendation"),
            "confidence": z.get("confidence"),
            "attribution": "descriptive",
        })
    return sorted(rows, key=lambda r: -abs(r.get("value") or 0))


def comparable_rows(zone: dict) -> list[dict]:
    """Count-only comps — seed has comparable_count, not a comparable collection."""
    n = int(zone.get("comparable_count") or 0)
    code = zone.get("zone_code") or "ZONE"
    return [{"name": f"{code}-CMP-{i+1}", "id": f"{code}-CMP-{i+1}", "value": 1, "attribution": "descriptive"} for i in range(min(n, 12))]


def asr_geo_value(d: dict, metric_id: str, zones: list | None = None):
    name = d.get("name")
    scoped = [z for z in (zones or []) if z.get("district") == name]
    if metric_id == "ZONE-02":
        if not scoped:
            return 0
        with_comps = [z for z in scoped if (z.get("comparable_count") or 0) > 0]
        return round(len(with_comps) / len(scoped), 2)
    if metric_id == "AREA-04":
        return len(scoped)
    if metric_id.startswith(("ZONE", "PEER", "AREA")):
        if not scoped:
            return 0
        return round(sum(z.get("divergence_pct") or 0 for z in scoped) / len(scoped), 1)
    if metric_id == "CIT-01":
        return d.get("grievances")
    if metric_id == "CIT-03":
        return None
    return d.get("grievances") if metric_id.startswith("CIT") else d.get("revenue_cr")


def simulate_asr(zone: dict, proposed_change_pct: float) -> dict:
    """Same formula as analytics.asr_simulate."""
    z = zone or {}
    current = z.get("current_asr") or 0
    new_asr = round(current * (1 + proposed_change_pct / 100), 0)
    market = z.get("market_rate") or 0
    new_div = round((market - new_asr) / new_asr * 100, 1) if new_asr else 0
    revenue_impact = round((z.get("transactions") or 0) * (new_asr - current) * 0.06 / 100000, 2)
    return {
        "zone": z.get("zone_code"),
        "district": z.get("district"),
        "current_asr": current,
        "proposed_asr": new_asr,
        "market_rate": market,
        "old_divergence": z.get("divergence_pct"),
        "new_divergence": new_div,
        "revenue_impact_lakh": revenue_impact,
        "transactions_affected": z.get("transactions"),
        "alignment_improved": abs(new_div) < abs(z.get("divergence_pct") or 0),
        "kind": "simulation",
        "note": "Simulation vs observed. Advisory only — not an automatic ASR revision.",
    }
