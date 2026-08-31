"""Risk / Network deep-dive helpers.

Numbers come from risk_cases, fraud_networks, district risk_index, and MIS
`_aggregate` (audit/deficiency/litigation/inspection only). Leakage shares and
network-driver weights are the same constants as analytics.risk_overview /
fraud_overview. Attribution is descriptive. Model output is not legal action.
"""
from __future__ import annotations

from analytics import _pct
from config.kpi_governance import retain_overlay_hold_ids

MONTH_ORDER = ("Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar")

# Same splits as analytics.risk_overview leakage[].
LEAKAGE_SHARES = (
    ("Undervaluation", 0.42),
    ("Misclassification", 0.21),
    ("Excess Concession", 0.16),
    ("Correction Abuse", 0.12),
    ("Structured Splits", 0.09),
)

# Same composition as analytics.fraud_overview drivers[].
NETWORK_DRIVER_WEIGHTS = (
    ("Shared Identifiers", 28),
    ("Cyclical Transfers", 22),
    ("Witness Concentration", 19),
    ("Rapid Re-sale", 16),
    ("Cross-Office Links", 15),
)

# Wave recovery recovered = confirmed exposure * 0.35
RECOVERY_COLLECTED_SHARE = 0.35

MIS_RSK_IDS = ("RSK-12", "RSK-13", "RSK-14", "RSK-15")

RECONCILE_NOTES = [
    "Risk.js screened is a hardcoded 1,250,000; catalog RSK-01 is UV/case count. Metric pages overlay risk_cases count, never the screened constant.",
    "Certify RSK-04 control total counts Mongo field score>=80 (fallback 40); GET /api/certify/status.rsk04_field_mapping dual-reads seed risk_score>=80 without rewriting the control total. Metric pages overlay count(risk_score>=80).",
    "Risk.js high_risk_precision is 78.4; certify RSK-05 is 41.0. Metric pages overlay confirmed/reviewed among score>=80 when cases exist.",
    "Risk.js false_positive_rate is 14.2; certify RSK-08 is 19.0. Metric pages overlay cleared/reviewed from the case mart.",
    "RSK-09 (avg review days) stays the certify constant — seed has sla_days_left, not review_cycle_days.",
    "Fraud.js critical is severity==Critical; catalog NW-02 is risk>=high. Overlay uses Critical/High or score>=80.",
    "Fraud.js cross_district / parties_connected / conversion_rate / false_network_rate keep semantic_gap vs NW-05 / NW-03 / NW-08 / NW-06. Overlay does not replace those catalog IDs with the dashboard aliases.",
    "NW-07 overlays sum(exposure_lakh)/100 from scoped networks (same grain as Fraud.js exposure_cr).",
    "NW transaction drill prefers network_transactions projected from transacted edges (same source/target/type). No invented amount, deed, or beneficiary fields. Empty collection falls back to edges.",
    "MIS RSK-01/02/04 (facts UV flags) are a different grain from risk_cases; metric pages overlay RSK-12/13/14/15 from facts only.",
    "Explainability weights match risk_case_detail. Analytical lead only — human review required; no automatic recovery or prosecution.",
]


def band_for_score(score) -> str:
    try:
        n = float(score or 0)
    except (TypeError, ValueError):
        n = 0
    if n >= 80:
        return "High"
    if n >= 50:
        return "Medium"
    return "Low"


def filter_risk_cases(cases: list, extras: dict | None = None, *, sro: str | None = None, sro_aliases: list | None = None, article: str | None = None) -> list:
    extra = extras or {}
    aliases = {a for a in (sro_aliases or ([sro] if sro else [])) if a}
    out = []
    for c in cases or []:
        if aliases and (c.get("sro") or "") not in aliases and (c.get("sro_name") or "") not in aliases:
            continue
        band = extra.get("riskBand")
        if band and band_for_score(c.get("risk_score")) != band:
            continue
        reason = extra.get("riskReason")
        if reason and (c.get("primary_reason") or "") != reason:
            continue
        status = extra.get("reviewStatus")
        if status and (c.get("status") or "") != status:
            continue
        art = extra.get("article") or article
        if art and c.get("article") and c.get("article") != art:
            continue
        out.append(c)
    return out


def filter_networks(nets: list, extras: dict | None = None) -> list:
    extra = extras or {}
    out = []
    wanted = extra.get("network")
    status = extra.get("investigationStatus")
    etype = extra.get("entityType")
    for n in nets or []:
        if wanted and (n.get("network_id") or n.get("id")) != wanted:
            continue
        if status and (n.get("status") or "") != status:
            continue
        if etype:
            nodes = n.get("nodes") or []
            if nodes and not any((nd.get("type") or "") == etype.lower() for nd in nodes):
                continue
        out.append(n)
    return out


def overlay_from_cases(snap: dict, cases: list, districts: list | None = None) -> dict:
    """Scoped risk_cases grain. Does not write the Risk.js screened constant onto RSK-01."""
    out = dict(snap or {})
    rows = cases or []
    high = [c for c in rows if (c.get("risk_score") or 0) >= 80]
    confirmed = [c for c in rows if c.get("status") == "Confirmed"]
    reviewed = [c for c in rows if c.get("status") in ("Confirmed", "Cleared", "Under Review")]
    cleared = [c for c in rows if c.get("status") == "Cleared"]
    exposure = sum(c.get("exposure_lakh") or 0 for c in rows)
    out["RSK-01"] = float(len(rows))
    out["RSK-02"] = round(exposure / 100.0, 1)
    out["RSK-04"] = float(len(high))
    out["RSK-06"] = float(len(confirmed))
    ds = districts or []
    if ds:
        out["RSK-03"] = round(sum(d.get("risk_index") or 0 for d in ds) / len(ds), 1)
    high_reviewed = [c for c in high if c.get("status") in ("Confirmed", "Cleared", "Under Review")]
    high_confirmed = [c for c in high if c.get("status") == "Confirmed"]
    if high_reviewed:
        out["RSK-05"] = _pct(len(high_confirmed), len(high_reviewed))
    if reviewed:
        out["RSK-08"] = _pct(len(cleared), len(reviewed))
    return out


def overlay_from_networks(snap: dict, nets: list) -> dict:
    """Scoped fraud_networks. Does not map dashboard aliases onto catalog IDs with semantic_gap."""
    out = dict(snap or {})
    rows = nets or []
    out["NW-01"] = float(len(rows))
    high = [
        n for n in rows
        if n.get("severity") in ("Critical", "High") or (n.get("risk_score") or 0) >= 80
    ]
    out["NW-02"] = float(len(high))
    out["NW-07"] = round(sum(n.get("exposure_lakh") or 0 for n in rows) / 100.0, 1)
    referred = [n for n in rows if n.get("status") == "Referred"]
    out["NW-08"] = float(len(referred))
    # Do not overlay NW-03/05/06 from parties / cross_district / false_network_rate.
    return retain_overlay_hold_ids(out, snap)


def facts_rsk_from_aggregate(values: dict) -> dict:
    """MIS audit/deficiency/litigation/inspection only. Never overlays RSK-01 from facts."""
    out = {}
    for mid in MIS_RSK_IDS:
        if values.get(mid) is not None:
            out[mid] = values[mid]
    return out


def score_histogram(cases: list) -> list[dict]:
    """Same 10-point buckets as analytics.risk_overview. Empty bins omitted."""
    hist = [0] * 10
    for c in cases or []:
        score = c.get("risk_score") or c.get("score") or 0
        hist[min(int(score // 10), 9)] += 1
    return [
        {"bucket": f"{i * 10}-{i * 10 + 10}", "count": hist[i], "attribution": "descriptive"}
        for i in range(10) if hist[i] > 0
    ]


def reason_pareto(cases: list) -> list[dict]:
    counts: dict[str, int] = {}
    for c in cases or []:
        reason = c.get("primary_reason") or "Unspecified"
        counts[reason] = counts.get(reason, 0) + 1
    return [
        {"driver": k, "impact": v, "attribution": "descriptive"}
        for k, v in sorted(counts.items(), key=lambda x: -x[1])
    ]


def leakage_waterfall(cases: list) -> list[dict]:
    """Potential exposure ₹ Lakh by indicator — same shares as analytics.risk_overview."""
    exposure = sum(c.get("exposure_lakh") or 0 for c in (cases or []))
    rows = []
    for name, share in LEAKAGE_SHARES:
        rows.append({
            "step": name, "value": round(exposure * share, 1), "kind": "add",
            "attribution": "descriptive", "language": "potential exposure",
        })
    if rows:
        rows.append({
            "step": "Potential exposure (reviewable)", "value": round(exposure, 1),
            "kind": "total", "attribution": "descriptive",
        })
    return rows


def risk_funnel(cases: list) -> list[dict]:
    """Alert → review → confirmation. Observed case mart only — not screened volume."""
    rows = cases or []
    high = [c for c in rows if (c.get("risk_score") or 0) >= 80]
    queue = [c for c in rows if c.get("status") in ("Open", "Under Review")]
    confirmed = [c for c in rows if c.get("status") == "Confirmed"]
    return [
        {"stage": "Risk alerts in queue", "count": len(rows), "id": "RSK-01", "attribution": "descriptive"},
        {"stage": "High-risk indicators (score ≥ 80)", "count": len(high), "id": "RSK-04", "attribution": "descriptive"},
        {"stage": "Requires officer review", "count": len(queue), "id": "RSK-04", "attribution": "descriptive"},
        {"stage": "Confirmed cases (official status)", "count": len(confirmed), "id": "RSK-06", "attribution": "descriptive"},
    ]


def recovery_pipeline(cases: list) -> dict:
    """Same recovered share and pipeline fractions as wave /risk/recovery."""
    confirmed = [c for c in (cases or []) if c.get("status") == "Confirmed"]
    exposure = round(sum(c.get("exposure_lakh") or 0 for c in confirmed), 1)
    recovered = round(exposure * RECOVERY_COLLECTED_SHARE, 1)
    n = len(confirmed)
    return {
        "confirmed_cases": n,
        "exposure_lakh": exposure,
        "recovered_lakh": recovered,
        "pipeline": [
            {"stage": "Notice issued", "count": max(1, n // 2) if n else 0, "attribution": "descriptive"},
            {"stage": "Hearing", "count": max(1, n // 3) if n else 0, "attribution": "descriptive"},
            {"stage": "Recovered", "count": max(1, n // 4) if n else 0, "attribution": "descriptive"},
        ],
        "attribution": "descriptive",
        "note": "Flag ≠ finding. Human sign-off required before recovery action.",
    }


def network_driver_rows() -> list[dict]:
    return [{"driver": k, "impact": v, "attribution": "descriptive"} for k, v in NETWORK_DRIVER_WEIGHTS]


REVIEW_DECISIONS = ("requires_review", "cleared", "confirmed", "override")

REVIEW_STATUS_MAP = {
    "requires_review": "Under Review",
    "cleared": "Cleared",
    "confirmed": "Confirmed",
    "override": None,
}


def language_for_status(status: str | None) -> str:
    if status == "Confirmed":
        return "confirmed (official case state)"
    if status == "Cleared":
        return "cleared — false-positive indicator"
    if status in ("Under Review", "In Review"):
        return "requires review"
    return "analytical lead"


def recommended_action(case: dict) -> str:
    status = (case or {}).get("status")
    score = (case or {}).get("risk_score") or 0
    if status == "Confirmed":
        return "Human review — prepare demand notice if authorised (not auto-issued)"
    if status == "Cleared":
        return "No action — closed as false-positive indicator"
    if score >= 80:
        return "Prioritise officer review — analytical lead only"
    if status == "Under Review":
        return "Continue review — do not auto-escalate"
    return "Triage lead — human review required"


def review_queue(cases: list, *, metric_id: str) -> list[dict]:
    out = []
    for c in cases or []:
        score = c.get("risk_score") or 0
        status = c.get("status") or "Open"
        if metric_id == "RSK-04" and score < 80:
            continue
        if metric_id == "RSK-06" and status != "Confirmed":
            continue
        if metric_id == "RSK-08" and status != "Cleared":
            continue
        out.append({
            "id": c.get("case_no") or c.get("id"),
            "title": c.get("case_no") or c.get("id"),
            "district": c.get("district"),
            "sro": c.get("sro"),
            "stage": status,
            "status": status,
            "severity": "High" if score >= 80 else "Medium",
            "score": score,
            "reason": c.get("primary_reason"),
            "exposure_lakh": c.get("exposure_lakh"),
            "remaining_sla": c.get("sla_days_left"),
            "owner": c.get("assignee"),
            "recommended_action": recommended_action(c),
            "human_review_required": True,
            "language": language_for_status(status),
            "metric": metric_id,
            "attribution": "descriptive",
        })
    out.sort(key=lambda r: -(r.get("score") or 0))
    return out


def mask_risk_case(row: dict, role: str | None) -> dict:
    out = {
        "type": "risk_case",
        "id": row.get("case_no") or row.get("id"),
        "district": row.get("district"),
        "sro": row.get("sro"),
        "score": row.get("risk_score"),
        "status": row.get("status"),
        "reason": row.get("primary_reason"),
        "exposure_lakh": row.get("exposure_lakh"),
        "sla_days_left": row.get("sla_days_left"),
        "created": row.get("created"),
        "assignee": row.get("assignee"),
        "band": band_for_score(row.get("risk_score")),
        "confidence": row.get("confidence"),
        "language": language_for_status(row.get("status")),
        "attribution": "descriptive",
    }
    if role and role != "IGR-HQ":
        out["assignee"] = "masked"
        exp = out.get("exposure_lakh")
        if isinstance(exp, (int, float)):
            out["exposure_lakh"] = "≥50" if exp >= 50 else "<50"
    return {k: v for k, v in out.items() if v is not None}


def confidence_pct(case: dict | None) -> float:
    v = (case or {}).get("confidence")
    if v is None:
        return 70.0
    try:
        n = float(v)
    except (TypeError, ValueError):
        return 70.0
    return round(n * 100.0, 1) if n <= 1 else round(n, 1)


def comparables_for_case(case: dict) -> list[dict]:
    """Same two comps as analytics.risk_case_detail — not a live valuation model."""
    c = case or {}
    base = c.get("asr_rate", 100)
    try:
        rate = float(base)
    except (TypeError, ValueError):
        rate = 100.0
    return [
        {"id": "CMP-1", "rate": round(rate * 0.95, 0), "distance_m": 120, "kind": "comparable"},
        {"id": "CMP-2", "rate": round(rate * 1.05, 0), "distance_m": 340, "kind": "comparable"},
    ]


def rule_hits_for_case(case: dict) -> list[dict]:
    reason = (case or {}).get("primary_reason") or "Unspecified"
    return [{"code": reason, "hit": True, "kind": "indicator"}]


def explainability(case: dict) -> dict:
    """Same feature list as analytics.risk_case_detail — not a live model payload."""
    c = case or {}
    score = c.get("risk_score")
    return {
        "risk_score": score,
        "risk_band": band_for_score(score),
        "reason_codes": [c.get("primary_reason") or "Unspecified"],
        "rule_hits": rule_hits_for_case(c),
        "top_reasons": [c.get("primary_reason") or "Undervaluation", "ASR gap", "Peer outlier"],
        "feature_weights": [
            {"feature": "ASR vs declared", "weight": 0.38},
            {"feature": "Peer P5 gap", "weight": 0.27},
            {"feature": "Article risk prior", "weight": 0.18},
            {"feature": "Party history", "weight": 0.17},
        ],
        "model_contributions": [
            {"feature": "ASR vs declared", "weight": 0.38},
            {"feature": "Peer P5 gap", "weight": 0.27},
            {"feature": "Article risk prior", "weight": 0.18},
            {"feature": "Party history", "weight": 0.17},
        ],
        "comparables": comparables_for_case(c),
        "model_version": "risk-rules-v1.2",
        "calculated_at": c.get("created") or c.get("updated_at"),
        "confidence": confidence_pct(c),
        "confidence_calibrated": c.get("confidence", 0.7),
        "human_outcome": language_for_status(c.get("status")),
        "human_status": c.get("status"),
        "disclaimer": "Analytical lead only — not an official finding. Human review required. Not an automatic allegation.",
    }


def mask_network(net: dict, role: str | None) -> dict:
    n = dict(net or {})
    nodes = []
    for nd in n.get("nodes") or []:
        label = nd.get("label") or nd.get("id")
        if role and role != "IGR-HQ" and (nd.get("type") or "") == "party":
            label = "masked"
        nodes.append({"id": nd.get("id"), "label": label, "type": nd.get("type"), "risk": nd.get("risk")})
    n["nodes"] = nodes
    n.pop("_id", None)
    if role and role != "IGR-HQ":
        n["name"] = n.get("network_id") or n.get("id")
    return n


def network_queue(nets: list, *, metric_id: str) -> list[dict]:
    out = []
    for n in nets or []:
        score = n.get("risk_score") or 0
        sev = n.get("severity") or ("High" if score >= 80 else "Medium")
        if metric_id == "NW-02" and sev not in ("Critical", "High") and score < 80:
            continue
        nid = n.get("network_id") or n.get("id")
        out.append({
            "id": nid,
            "title": n.get("name") or nid,
            "district": n.get("district"),
            "severity": sev,
            "status": n.get("status"),
            "score": score,
            "reason": "Network lead",
            "exposure_lakh": n.get("exposure_lakh"),
            "owner": None,
            "recommended_action": "Open graph — human investigation required",
            "human_review_required": True,
            "language": "analytical lead",
            "metric": metric_id,
            "attribution": "descriptive",
        })
    out.sort(key=lambda r: -(r.get("score") or 0))
    return out


def entity_rows(net: dict, extras: dict | None = None) -> list[dict]:
    etype = (extras or {}).get("entityType")
    wanted = (extras or {}).get("entity")
    rows = []
    for nd in (net or {}).get("nodes") or []:
        if etype and (nd.get("type") or "") != etype.lower():
            continue
        if wanted and nd.get("id") != wanted:
            continue
        rows.append({
            "name": nd.get("label") or nd.get("id"),
            "id": nd.get("id"),
            "code": nd.get("id"),
            "value": nd.get("risk"),
            "entityType": nd.get("type"),
            "attribution": "descriptive",
        })
    return sorted(rows, key=lambda r: -(r.get("value") or 0))


def relationship_rows(net: dict, entity_id: str | None = None) -> list[dict]:
    rows = []
    for e in (net or {}).get("edges") or []:
        if entity_id and e.get("source") != entity_id and e.get("target") != entity_id:
            continue
        rows.append({
            "name": f"{e.get('source')} → {e.get('target')}",
            "id": f"{e.get('source')}:{e.get('target')}:{e.get('type')}",
            "value": 1,
            "entityType": e.get("type"),
            "attribution": "descriptive",
        })
    return rows


def reason_heatmap(districts: list, cases: list) -> list[dict]:
    reasons = sorted({c.get("primary_reason") or "Unspecified" for c in (cases or [])}) or ["Unspecified"]
    rows = []
    for d in districts or []:
        name = d.get("name")
        scoped = [c for c in (cases or []) if c.get("district") == name]
        for reason in reasons:
            rows.append({
                "district": name,
                "riskReason": reason,
                "article": reason,
                "value": len([c for c in scoped if (c.get("primary_reason") or "Unspecified") == reason]),
                "attribution": "descriptive",
            })
    return rows


def network_heatmap(districts: list, nets: list) -> list[dict]:
    rows = []
    for d in districts or []:
        name = d.get("name")
        scoped = [n for n in (nets or []) if n.get("district") == name]
        rows.append({
            "district": name,
            "severity": "All",
            "article": "Networks",
            "value": len(scoped),
            "attribution": "descriptive",
        })
        rows.append({
            "district": name,
            "severity": "High",
            "article": "Critical/High",
            "value": len([n for n in scoped if n.get("severity") in ("Critical", "High")]),
            "attribution": "descriptive",
        })
    return rows


def monthly_rsk_series(cases: list, metric_id: str) -> list[dict]:
    buckets: dict[str, list] = {m: [] for m in MONTH_ORDER}
    for c in cases or []:
        raw = (c.get("created") or "")[5:7]
        try:
            month_i = int(raw)
        except (TypeError, ValueError):
            continue
        cal = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
        label = cal[month_i - 1] if 1 <= month_i <= 12 else None
        if label in buckets:
            buckets[label].append(c)
    series = []
    for m in MONTH_ORDER:
        rows = buckets[m]
        if not rows:
            continue
        if metric_id in ("RSK-02",):
            val = round(sum(c.get("exposure_lakh") or 0 for c in rows) / 100.0, 1)
        elif metric_id in ("RSK-04",):
            val = len([c for c in rows if (c.get("risk_score") or 0) >= 80])
        elif metric_id in ("RSK-06",):
            val = len([c for c in rows if c.get("status") == "Confirmed"])
        elif metric_id in ("RSK-03",):
            val = round(sum(c.get("risk_score") or 0 for c in rows) / len(rows), 1)
        else:
            val = len(rows)
        series.append({"period": m, "value": val, "attribution": "descriptive"})
    return series


def rsk_geo_value(d: dict, metric_id: str, cases: list | None = None, nets: list | None = None):
    name = d.get("name")
    scoped_c = [c for c in (cases or []) if c.get("district") == name]
    scoped_n = [n for n in (nets or []) if n.get("district") == name]
    if metric_id == "RSK-03":
        return d.get("risk_index")
    if metric_id == "RSK-02":
        return round(sum(c.get("exposure_lakh") or 0 for c in scoped_c) / 100.0, 1)
    if metric_id == "RSK-04":
        return len([c for c in scoped_c if (c.get("risk_score") or 0) >= 80])
    if metric_id == "RSK-06":
        return len([c for c in scoped_c if c.get("status") == "Confirmed"])
    if metric_id.startswith("RSK"):
        return len(scoped_c) if scoped_c else d.get("risk_index")
    if metric_id == "NW-07":
        return round(sum(n.get("exposure_lakh") or 0 for n in scoped_n) / 100.0, 1)
    if metric_id == "NW-02":
        return len([n for n in scoped_n if n.get("severity") in ("Critical", "High") or (n.get("risk_score") or 0) >= 80])
    if metric_id.startswith("NW"):
        return len(scoped_n)
    return d.get("risk_index")


def division_rsk_rows(districts: list, metric_id: str, cases: list | None = None, nets: list | None = None) -> list[dict]:
    groups: dict[str, list] = {}
    for d in districts or []:
        groups.setdefault(d.get("division") or "—", []).append(d)
    rows = []
    for name, ds in groups.items():
        names = {x.get("name") for x in ds}
        risk_idx = round(sum(x.get("risk_index") or 0 for x in ds) / len(ds), 1) if ds else 0
        scoped_c = [c for c in (cases or []) if c.get("district") in names or c.get("division") == name]
        scoped_n = [n for n in (nets or []) if n.get("district") in names or n.get("division") == name]
        if metric_id == "RSK-03":
            val = risk_idx
        elif metric_id == "RSK-02":
            val = round(sum(c.get("exposure_lakh") or 0 for c in scoped_c) / 100.0, 1)
        elif metric_id == "RSK-04":
            val = len([c for c in scoped_c if (c.get("risk_score") or 0) >= 80])
        elif metric_id == "RSK-06":
            val = len([c for c in scoped_c if c.get("status") == "Confirmed"])
        elif metric_id.startswith("RSK"):
            val = len(scoped_c)
        elif metric_id == "NW-07":
            val = round(sum(n.get("exposure_lakh") or 0 for n in scoped_n) / 100.0, 1)
        elif metric_id == "NW-02":
            val = len([n for n in scoped_n if n.get("severity") in ("Critical", "High") or (n.get("risk_score") or 0) >= 80])
        else:
            val = len(scoped_n)
        rows.append({
            "name": name,
            "division": name,
            "value": val,
            "risk_index": risk_idx,
            "attribution": "descriptive",
        })
    return sorted(rows, key=lambda r: -(r.get("value") or 0))


def _month_buckets(cases: list) -> dict[str, list]:
    buckets: dict[str, list] = {m: [] for m in MONTH_ORDER}
    cal = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    for c in cases or []:
        raw = (c.get("created") or "")[5:7]
        try:
            month_i = int(raw)
        except (TypeError, ValueError):
            continue
        label = cal[month_i - 1] if 1 <= month_i <= 12 else None
        if label in buckets:
            buckets[label].append(c)
    return buckets


def confidence_histogram(cases: list) -> list[dict]:
    hist = [0] * 10
    for c in cases or []:
        pct = confidence_pct(c)
        hist[min(int(pct // 10), 9)] += 1
    return [{"bucket": f"{i * 10}-{i * 10 + 10}", "count": hist[i], "attribution": "descriptive"} for i in range(10)]


def fp_trend(cases: list) -> list[dict]:
    """False-positive indicator trend: cleared / reviewed by month."""
    series = []
    for month, rows in _month_buckets(cases).items():
        if not rows:
            continue
        reviewed = [c for c in rows if c.get("status") in ("Confirmed", "Cleared", "Under Review")]
        cleared = [c for c in rows if c.get("status") == "Cleared"]
        if not reviewed:
            continue
        series.append({
            "period": month,
            "value": _pct(len(cleared), len(reviewed)),
            "attribution": "descriptive",
        })
    return series


def recovery_trend(cases: list) -> list[dict]:
    """Same 0.35 collected share as wave recovery, applied monthly to confirmed exposure."""
    series = []
    for month, rows in _month_buckets(cases).items():
        confirmed = [c for c in rows if c.get("status") == "Confirmed"]
        if not confirmed:
            continue
        exposure = sum(c.get("exposure_lakh") or 0 for c in confirmed)
        series.append({
            "period": month,
            "value": round(exposure * RECOVERY_COLLECTED_SHARE, 1),
            "attribution": "descriptive",
        })
    return series


TXN_EDGE_KINDS = frozenset({"transacted", "transaction", "sale", "transfer"})


def transaction_doc_from_edge(net: dict, edge: dict) -> dict | None:
    """Copy observed edge fields onto a transaction doc. Does not invent amount or parties."""
    kind = (edge.get("type") or "").lower()
    if kind not in TXN_EDGE_KINDS:
        return None
    src, tgt = edge.get("source"), edge.get("target")
    typ = edge.get("type") or "transacted"
    nid = net.get("network_id") or net.get("id")
    return {
        "id": f"{nid}:{src}:{tgt}:{typ}",
        "network_id": nid,
        "district": net.get("district"),
        "division": net.get("division"),
        "source": src,
        "target": tgt,
        "type": typ,
        "kind": "transaction",
        "attribution": "projected_from_edge",
    }


def project_network_transactions(nets: list) -> list[dict]:
    out: dict[str, dict] = {}
    for net in nets or []:
        for edge in (net.get("edges") or []):
            doc = transaction_doc_from_edge(net, edge)
            if doc:
                out[doc["id"]] = doc
    return list(out.values())


def transaction_rows(net: dict, entity_id: str | None = None, txns: list | None = None) -> list[dict]:
    """Dedicated network_transactions when present; otherwise transacted edges."""
    if txns:
        rows = []
        nid = (net or {}).get("network_id") or (net or {}).get("id")
        for t in txns:
            if nid and t.get("network_id") not in (None, nid):
                continue
            if entity_id and t.get("source") != entity_id and t.get("target") != entity_id:
                continue
            rows.append({
                "name": f"{t.get('source')} → {t.get('target')}",
                "id": t.get("id") or f"{t.get('source')}:{t.get('target')}:{t.get('type')}",
                "value": 1,
                "entityType": t.get("type") or "transacted",
                "kind": "transaction",
                "attribution": t.get("attribution") or "network_transactions",
            })
        return rows
    rows = []
    for e in (net or {}).get("edges") or []:
        kind = (e.get("type") or "").lower()
        if kind not in TXN_EDGE_KINDS:
            continue
        if entity_id and e.get("source") != entity_id and e.get("target") != entity_id:
            continue
        rows.append({
            "name": f"{e.get('source')} → {e.get('target')}",
            "id": f"{e.get('source')}:{e.get('target')}:{e.get('type')}",
            "value": 1,
            "entityType": e.get("type") or "transacted",
            "kind": "transaction",
            "attribution": "descriptive",
        })
    return rows


def centrality_ranking(net: dict) -> list[dict]:
    """Degree from observed edges — not a proprietary centrality model."""
    degree: dict[str, int] = {}
    labels: dict[str, dict] = {}
    for nd in (net or {}).get("nodes") or []:
        nid = nd.get("id")
        if nid:
            degree[nid] = 0
            labels[nid] = nd
    for e in (net or {}).get("edges") or []:
        for key in ("source", "target"):
            nid = e.get(key)
            if nid:
                degree[nid] = degree.get(nid, 0) + 1
    rows = []
    for nid, deg in sorted(degree.items(), key=lambda x: -x[1]):
        nd = labels.get(nid) or {}
        rows.append({
            "id": nid,
            "name": nd.get("label") or nid,
            "entityType": nd.get("type"),
            "degree": deg,
            "risk": nd.get("risk"),
            "attribution": "descriptive",
        })
    return rows


def shared_identifier_rows(net: dict) -> list[dict]:
    rows = []
    for e in (net or {}).get("edges") or []:
        kind = (e.get("type") or "").lower()
        if "shared" not in kind and kind not in ("identifier", "shared-identifier"):
            continue
        rows.append({
            "id": f"{e.get('source')}:{e.get('target')}",
            "source": e.get("source"),
            "target": e.get("target"),
            "kind": e.get("type") or "shared-identifier",
            "attribution": "descriptive",
        })
    return rows


def community_clusters(net: dict) -> list[dict]:
    """Type grouping of nodes — not Louvain / proprietary community detection."""
    groups: dict[str, int] = {}
    for nd in (net or {}).get("nodes") or []:
        t = nd.get("type") or "unspecified"
        groups[t] = groups.get(t, 0) + 1
    return [{"cluster": k, "count": v, "attribution": "descriptive"} for k, v in sorted(groups.items(), key=lambda x: -x[1])]


def cycle_flags(nets: list) -> list[dict]:
    rows = []
    for n in nets or []:
        count = n.get("cycle_count")
        if not count:
            continue
        rows.append({
            "id": n.get("network_id") or n.get("id"),
            "district": n.get("district"),
            "cycle_count": count,
            "kind": "round-trip indicator",
            "language": "anomaly — requires review",
            "attribution": "descriptive",
        })
    return rows


def exposure_pareto(nets: list) -> list[dict]:
    rows = []
    for n in nets or []:
        rows.append({
            "driver": n.get("network_id") or n.get("id") or n.get("name"),
            "impact": n.get("exposure_lakh") or 0,
            "district": n.get("district"),
            "attribution": "descriptive",
        })
    return sorted(rows, key=lambda r: -(r.get("impact") or 0))


def geo_concentration(nets: list) -> list[dict]:
    counts: dict[str, dict] = {}
    for n in nets or []:
        name = n.get("district") or "—"
        bucket = counts.setdefault(name, {"district": name, "count": 0, "exposure_lakh": 0})
        bucket["count"] += 1
        bucket["exposure_lakh"] = round(bucket["exposure_lakh"] + (n.get("exposure_lakh") or 0), 1)
    return sorted(counts.values(), key=lambda r: -r["count"])


def ownership_timeline(net: dict) -> list[dict]:
    """Edge types only — no invented dates. Wave /fraud/entity timeline is a sample, not reused as observed."""
    rows = []
    for e in (net or {}).get("edges") or []:
        rows.append({
            "event": e.get("type") or "link",
            "from": e.get("source"),
            "to": e.get("target"),
            "kind": "relationship",
            "attribution": "descriptive",
        })
    return rows


def investigative_pack(net: dict, role: str | None) -> dict:
    """Purpose-based evidence from graph nodes/edges. Does not invent payments, addresses, or IDs."""
    masked = mask_network(net, role)
    nodes = masked.get("nodes") or []
    edges = masked.get("edges") or []
    by_type: dict[str, list] = {}
    for nd in nodes:
        by_type.setdefault(nd.get("type") or "unspecified", []).append({
            "id": nd.get("id"),
            "label": nd.get("label"),
            "type": nd.get("type"),
            "risk": nd.get("risk"),
        })
    rels: dict[str, list] = {}
    for e in edges:
        rels.setdefault(e.get("type") or "link", []).append({
            "source": e.get("source"),
            "target": e.get("target"),
            "type": e.get("type"),
        })
    return {
        "network_id": masked.get("network_id") or masked.get("id"),
        "district": masked.get("district"),
        "status": masked.get("status"),
        "cycle_count": masked.get("cycle_count"),
        "parties": by_type.get("party") or [],
        "properties": by_type.get("property") or [],
        "witnesses": by_type.get("witness") or [],
        "intermediaries": by_type.get("intermediary") or by_type.get("agent") or [],
        "documents": rels.get("transacted") or rels.get("transaction") or [],
        "shared_identifiers": rels.get("shared-identifier") or rels.get("shared_identifier") or [],
        "witness_links": rels.get("witnessed") or [],
        "payments": [],
        "refund_beneficiary_links": [],
        "common_addresses": [],
        "ownership_history": ownership_timeline(masked),
        "masked": role != "IGR-HQ",
        "note": "Party labels masked for non-HQ. Payments, contact identifiers, and addresses are not in the network mart.",
        "language": "investigative lead — requires review",
    }


def validate_review_decision(decision: str, reason: str | None, override_reason: str | None) -> str | None:
    if decision not in REVIEW_DECISIONS:
        return "Decision must be requires_review, cleared, confirmed, or override"
    if not (reason or "").strip():
        return "Review reason is required"
    if decision == "override" and not (override_reason or "").strip():
        return "Override reason is required"
    return None
