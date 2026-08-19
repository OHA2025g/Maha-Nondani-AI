"""Revenue / Registration deep-dive helpers.

All numbers come from existing snapshot ratios, ARTICLE_SHARE, district marts,
or registration_facts (MIS formulas). Attribution is descriptive unless noted.
"""
from __future__ import annotations

from analytics import ARTICLE_SHARE, _article_mix, _pct, _urban_rural

ADDITIVE_IDS = {
    "REV-01", "REV-02", "REV-03", "REV-04", "REV-05", "REV-06", "REV-07",
    "REV-09", "REV-10", "REV-12",
    "REG-01", "REG-02", "REG-08", "REG-09", "REG-11", "REG-17", "REG-18",
}

# Command Centre rounds net revenue to 0 decimals; metric pages keep 2.
RECONCILE_NOTES = [
    "Dashboard field net_revenue_cr is round(sum(revenue_cr), 0); catalog REV-06 is round(sum(revenue_cr), 2).",
    "Command Centre REG-01 uses districts.registrations; MIS REG-11 uses registration_facts completed count.",
    "REV-01/02/03/04/05 are catalog splits of district net revenue (0.85 / 0.12 / 0.03 / 0.08 / 1.08) — not a second ledger.",
    "Decomposition labels are descriptive contribution, not statistical causation or model attribution.",
]

PROPERTY_SHARE = None  # no governed property-use mart on the district snapshot; facts only


def scale_snap(snap: dict, share: float, scoped: list) -> dict:
    """Scale additive snapshot IDs by geo share; recompute achievement from scoped districts."""
    out = dict(snap or {})
    if share is None or abs(share - 1.0) < 1e-9:
        return out
    for mid in ADDITIVE_IDS:
        if mid in out and out[mid] is not None:
            try:
                out[mid] = round(float(out[mid]) * share, 2)
            except (TypeError, ValueError):
                continue
    rev = sum(d.get("revenue_cr") or 0 for d in scoped)
    tgt = sum(d.get("target_cr") or 0 for d in scoped)
    if "REV-08" in out:
        out["REV-08"] = _pct(rev, tgt)
    if "REV-09" in out:
        out["REV-09"] = round(max(tgt - rev, 0), 2)
    if "REV-05" in out and "REV-06" in out and out.get("REV-06") is not None:
        out["REV-04"] = round(float(out["REV-06"]) * 0.08, 2)
        out["REV-05"] = round(float(out["REV-06"]) * 1.08, 2)
        out["REV-01"] = round(float(out["REV-06"]) * 0.85, 2)
        out["REV-02"] = round(float(out["REV-06"]) * 0.12, 2)
        out["REV-03"] = round(float(out["REV-06"]) * 0.03, 2)
    regs = sum(d.get("registrations") or 0 for d in scoped)
    urban = [d for d in scoped if d.get("tier1")]
    rural = [d for d in scoped if not d.get("tier1")]
    urban_regs = sum(d.get("registrations") or 0 for d in urban)
    rural_regs = sum(d.get("registrations") or 0 for d in rural)
    if regs:
        out["REG-05"] = _pct(urban_regs, regs)
        out["REG-06"] = _pct(rural_regs, regs)
    return out


def waterfall_from_snap(snap: dict) -> list[dict]:
    s = snap or {}
    rows = [
        {"step": "Gross stamp duty", "id": "REV-01", "value": s.get("REV-01"), "kind": "add"},
        {"step": "Registration fee", "id": "REV-02", "value": s.get("REV-02"), "kind": "add"},
        {"step": "Other levy / cess", "id": "REV-03", "value": s.get("REV-03"), "kind": "add"},
        {"step": "Gross collections", "id": "REV-05", "value": s.get("REV-05"), "kind": "total"},
        {"step": "Refunds paid", "id": "REV-04", "value": s.get("REV-04"), "kind": "sub"},
        {"step": "Refund-adjusted net", "id": "REV-06", "value": s.get("REV-06"), "kind": "total"},
    ]
    return [r for r in rows if r["value"] is not None]


def enrich_series(points: list, snap: dict | None = None, fy: str | None = None) -> list[dict]:
    """Add cumulative, prior-year (REV-07 ratio 1/1.05), run-rate forecast, and a descriptive band."""
    series = []
    running = 0.0
    prior_ratio = 1.05
    for p in points or []:
        val = p.get("value")
        if val is None:
            val = p.get("revenue")
        tgt = p.get("target")
        try:
            running += float(val or 0)
        except (TypeError, ValueError):
            pass
        try:
            prior = round(float(val or 0) / prior_ratio, 2) if val is not None else None
        except (TypeError, ValueError):
            prior = None
        low = high = None
        if val is not None:
            try:
                v = float(val)
                low = round(v * 0.9, 2)
                high = round(v * 1.1, 2)
            except (TypeError, ValueError):
                pass
        series.append({
            "period": p.get("period"),
            "value": val,
            "target": tgt,
            "cumulative": round(running, 2),
            "prior": prior,
            "forecast": None,
            "band_low": low,
            "band_high": high,
        })
    if series:
        n = len(series)
        pace = running / max(n, 1)
        projected = round(pace * 12, 2)
        last = series[-1]
        last["forecast"] = projected
        snap_rr = (snap or {}).get("REV-10")
        if snap_rr is not None:
            last["forecast"] = snap_rr
    return series


def article_rows(rev: float, article: str | None = None) -> list[dict]:
    mix = _article_mix(rev, article)
    out = []
    for r in mix:
        out.append({
            "name": r["article"],
            "article": r["article"],
            "value": r["revenue_cr"],
            "share": r["share"],
            "selected": r.get("selected"),
            "attribution": "descriptive",
        })
    return out


def heatmap_district_article(districts: list) -> list[dict]:
    rows = []
    for d in districts or []:
        rev = d.get("revenue_cr") or 0
        for name, share in (("Sale Deed", 0.42), ("Gift", 0.12), ("Lease", 0.18), ("Mortgage", 0.15), ("Other", 0.13)):
            rows.append({
                "district": d.get("name"),
                "division": d.get("division"),
                "article": name,
                "value": round(rev * share, 2),
                "attribution": "descriptive",
            })
    return rows


def decompose_change(districts: list, snap: dict, series: list | None = None) -> list[dict]:
    """Descriptive contribution of known catalog components. Not causal."""
    s = snap or {}
    ur = _urban_rural(districts or [])
    rev = s.get("REV-06") or sum(d.get("revenue_cr") or 0 for d in (districts or []))
    factors = []
    if s.get("REG-01") is not None:
        factors.append({
            "factor": "transaction_volume", "label": "Transaction volume (REG-01)",
            "impact": s.get("REG-01"), "attribution": "descriptive", "related": "REG-01",
        })
    if s.get("REG-02") is not None:
        factors.append({
            "factor": "consideration_value", "label": "Consideration (REG-02)",
            "impact": s.get("REG-02"), "attribution": "descriptive", "related": "REG-02",
        })
    sale = round(float(rev or 0) * ARTICLE_SHARE.get("Sale Deed", 0.42), 2)
    factors.append({
        "factor": "instrument_mix", "label": "Sale Deed share of net (descriptive)",
        "impact": sale, "attribution": "descriptive", "related": "REV-13",
    })
    factors.append({
        "factor": "geographic_mix", "label": "Urban revenue (tier-1 districts)",
        "impact": ur.get("urban_revenue_cr"), "attribution": "descriptive", "related": "REG-05",
    })
    if s.get("REV-04") is not None:
        factors.append({
            "factor": "refund_effect", "label": "Refunds paid (REV-04)",
            "impact": s.get("REV-04"), "attribution": "descriptive", "related": "REV-04",
        })
    if s.get("REG-18") is not None:
        factors.append({
            "factor": "high_value_transaction_effect", "label": "High-value consideration (REG-18)",
            "impact": s.get("REG-18"), "attribution": "descriptive", "related": "REG-18",
        })
    if s.get("REV-12") is not None:
        factors.append({
            "factor": "working_day_effect", "label": "Working-day pace (REV-12)",
            "impact": s.get("REV-12"), "attribution": "descriptive", "related": "REV-12",
        })
    if series:
        months = [p for p in series if p.get("value") is not None]
        if months:
            peak = max(months, key=lambda p: float(p.get("value") or 0))
            factors.append({
                "factor": "seasonality", "label": f"Peak month {peak.get('period')}",
                "impact": peak.get("value"), "attribution": "descriptive", "related": "REG-11",
            })
    return factors


def mutation_funnel(snap: dict) -> list[dict]:
    s = snap or {}
    starts = s.get("REG-08")
    done = s.get("REG-09")
    completed = s.get("REG-01") or s.get("REG-11")
    mutated_pct = s.get("REG-14")
    mutated = None
    if completed is not None and mutated_pct is not None:
        try:
            mutated = round(float(completed) * float(mutated_pct) / 100.0, 0)
        except (TypeError, ValueError):
            mutated = None
    stages = [
        {"stage": "Online starts", "id": "REG-08", "count": starts},
        {"stage": "Online completions", "id": "REG-09", "count": done},
        {"stage": "Completed registrations", "id": "REG-01", "count": completed},
        {"stage": "Mutated (descriptive)", "id": "REG-14", "count": mutated},
    ]
    return [x for x in stages if x["count"] is not None]


def compare_pack(*, current, snap: dict, fy: str, compare_to: str | None, target, forecast, state_value, peer, family: str | None = None) -> dict:
    s = snap or {}
    prior = s.get("REV-07") if not (family or "").startswith("REG") else None
    yoy = s.get("REV-11") if not (family or "").startswith("REG") else None
    delta_prior = None
    if current is not None and prior is not None:
        try:
            delta_prior = round(float(current) - float(prior), 2)
        except (TypeError, ValueError):
            delta_prior = None
    vs_state = None
    if current is not None and state_value is not None:
        try:
            vs_state = round(float(current) - float(state_value), 2)
        except (TypeError, ValueError):
            vs_state = None
    vs_target = None
    if current is not None and target is not None:
        try:
            vs_target = round(float(current) - float(target), 2)
        except (TypeError, ValueError):
            vs_target = None
    vs_forecast = None
    if current is not None and forecast is not None:
        try:
            vs_forecast = round(float(current) - float(forecast), 2)
        except (TypeError, ValueError):
            vs_forecast = None
    return {
        "current": {"fy": fy, "value": current},
        "compare": {"fy": compare_to or "2024-25", "value": prior, "label": "prior_period"},
        "prior_period": {"fy": compare_to or "2024-25", "value": prior, "delta": delta_prior},
        "yoy": yoy,
        "delta": delta_prior,
        "vs_target": {"target": target, "delta": vs_target},
        "vs_forecast": {"forecast": forecast, "delta": vs_forecast, "attribution": "run_rate"},
        "vs_state": {"value": state_value, "delta": vs_state},
        "peer": peer,
        "modes": ["prior_period", "yoy", "vs_target", "vs_forecast", "vs_state", "peer"],
    }


def mask_transaction(row: dict, role: str | None) -> dict:
    """Strip party PII. Non-HQ roles see consideration as a band."""
    cons = row.get("consideration")
    duty = row.get("duty") or row.get("stamp_duty")
    fee = row.get("fee") or row.get("reg_fee")
    if role and role != "IGR-HQ":
        try:
            n = float(cons or 0)
            if n >= 10_000_000:
                cons = "≥ ₹1 Cr"
            elif n >= 1_000_000:
                cons = "₹10 L–1 Cr"
            else:
                cons = "< ₹10 L"
        except (TypeError, ValueError):
            cons = "—"
        duty = "masked"
        fee = "masked"
    return {
        "id": row.get("id"),
        "date": row.get("date") or row.get("period"),
        "article": row.get("article") or row.get("instrument") or row.get("document_type"),
        "consideration": cons,
        "duty": duty,
        "fee": fee,
        "district": row.get("district"),
        "sro": row.get("sro") or row.get("location"),
        "status": row.get("status") or "Completed",
    }


def sample_transactions(geo_key: str, article: str | None, role: str | None, extra: list | None = None) -> list[dict]:
    art = article or "Sale Deed"
    rows = extra or [
        {
            "id": f"TX-{geo_key}-{i}",
            "date": f"2025-{(i % 12) + 1:02d}-{10 + (i % 18):02d}",
            "article": art if i % 2 else "Lease",
            "consideration": 2_400_000 * i,
            "duty": round(12.5 * i, 1),
            "fee": round(1.8 * i, 1),
            "district": geo_key,
            "sro": geo_key,
            "status": "Completed",
        }
        for i in range(1, 8)
    ]
    return [mask_transaction(r, role) for r in rows]


def facts_kpis_from_aggregate(values: dict) -> dict:
    """Map MIS `_aggregate` values onto catalog REG-11..18 without new formulas."""
    out = {}
    for mid in ("REG-11", "REG-12", "REG-13", "REG-14", "REG-15", "REG-16", "REG-17", "REG-18"):
        if mid in values and values[mid] is not None:
            out[mid] = values[mid]
    return out


def property_mix_from_docs(docs: list | None) -> list[dict]:
    """Observed property_type counts from registration_facts. Empty if the mart is absent."""
    counts: dict[str, int] = {}
    for d in docs or []:
        key = d.get("property_type") or d.get("property_use") or d.get("land_type")
        if not key:
            continue
        counts[str(key)] = counts.get(str(key), 0) + 1
    return [
        {"driver": k, "impact": v, "attribution": "descriptive"}
        for k, v in sorted(counts.items(), key=lambda x: -x[1])
    ]
