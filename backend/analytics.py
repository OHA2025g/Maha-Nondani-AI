from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from datetime import datetime, timezone, timedelta
from db import db
from auth import get_current_user
from rbac import (
    effective_scope, filter_districts, filter_sros, filter_by_district_field,
    parse_perspective, require_perm,
)
from metrics import stamp_kpis
from audit import log_event
from metric_errors import UnauthorizedScope

router = APIRouter(prefix="/api", tags=["analytics"])
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


async def _districts(scope: dict | None = None):
    rows = await db.districts.find({}, {"_id": 0}).to_list(200)
    return filter_districts(rows, scope or {"role": "IGR-HQ"})


async def _sros(scope: dict | None = None):
    rows = await db.sros.find({}, {"_id": 0}).to_list(500)
    return filter_sros(rows, scope or {"role": "IGR-HQ"})


def _pct(a, b):
    return round(a / b * 100, 1) if b else 0.0


KPI_CODES = {
    "net_revenue_cr": "REV-06", "achievement": "REV-08", "registrations": "REG-01",
    "online_share": "SRV-10", "sla_compliance": "SRV-03", "pendency": "PEN-01",
    "risk_index": "RSK-03", "availability": "SYS-01",
}

ARTICLE_SHARE = {
    "Sale Deed": 0.42, "Gift": 0.12, "Lease": 0.18, "Mortgage": 0.15, "Other": 0.13,
    "Sale": 0.42,
}

HEALTH_SYSTEMS = [
    {"name": "i-SARITA Registration", "status": "Healthy", "value": 99.6},
    {"name": "Payments / Treasury", "status": "Healthy", "value": 99.1},
    {"name": "e-ASR / GIS", "status": "Degraded", "value": 96.3},
    {"name": "CRM / Appointments", "status": "Healthy", "value": 98.8},
]


def _empty_district_kpis():
    return {
        "net_revenue_cr": 0, "target_cr": 0, "achievement": 0, "registrations": 0,
        "online_share": 0, "sla_compliance": 0, "pendency": 0, "risk_index": 0, "availability": 99.4,
    }


def _kpis_from_districts(districts, scale: float = 1.0):
    if not districts:
        return stamp_kpis(_empty_district_kpis(), KPI_CODES)
    n = len(districts)
    rev = sum(d.get("revenue_cr") or 0 for d in districts) * scale
    tgt = sum(d.get("target_cr") or 0 for d in districts) * scale
    regs = sum(d.get("registrations") or 0 for d in districts) * scale
    pend = sum(d.get("pendency") or 0 for d in districts) * scale
    sla = round(sum(d.get("sla_compliance") or 0 for d in districts) / n, 1)
    online = round(sum(d.get("online_share") or 0 for d in districts) / n, 1)
    risk = round(sum(d.get("risk_index") or 0 for d in districts) / n, 1)
    return stamp_kpis({
        "net_revenue_cr": round(rev, 0), "target_cr": round(tgt, 0),
        "achievement": _pct(rev, tgt),
        "registrations": round(regs, 0), "online_share": online,
        "sla_compliance": sla, "pendency": round(pend, 0), "risk_index": risk,
        "availability": 99.4,
    }, KPI_CODES)


def _article_mix(rev: float, article: str | None = None):
    rows = [
        {"article": name, "share": round(share * 100, 0), "revenue_cr": round(rev * share, 0)}
        for name, share in (("Sale Deed", 0.42), ("Gift", 0.12), ("Lease", 0.18),
                            ("Mortgage", 0.15), ("Other", 0.13))
    ]
    if article:
        for r in rows:
            r["selected"] = r["article"] == article
    return rows


def _urban_rural(districts):
    urban = [d for d in districts if d.get("tier1")]
    rural = [d for d in districts if not d.get("tier1")]
    return {
        "urban_revenue_cr": round(sum(d.get("revenue_cr") or 0 for d in urban), 0),
        "rural_revenue_cr": round(sum(d.get("revenue_cr") or 0 for d in rural), 0),
        "urban_regs": sum(d.get("registrations") or 0 for d in urban),
        "rural_regs": sum(d.get("registrations") or 0 for d in rural),
    }


def _filter_trend_fy(trend: list, fy: str | None):
    if not trend:
        return []
    if not fy:
        return trend[-18:]
    parts = fy.split("-")
    years = {p[-2:] for p in parts if p}
    filtered = [p for p in trend if any(y in (p.get("period") or "") for y in years)]
    return (filtered or trend)[-18:]


def _scale_trend(trend: list, share: float):
    out = []
    for p in trend:
        out.append({
            **p,
            "revenue": round((p.get("revenue") or 0) * share, 1),
            "target": round((p.get("target") or 0) * share, 1),
        })
    return out


def _metric_rank_key(metric: str | None):
    prefix = (metric or "REV-06")[:3]
    if prefix == "REG":
        return "registrations"
    if prefix == "PEN":
        return "pendency"
    if prefix == "RSK":
        return "risk_index"
    if prefix == "SRV" and metric in ("SRV-03",):
        return "sla_compliance"
    if metric == "SRV-10":
        return "online_share"
    if metric == "REV-08":
        return "achievement"
    return "revenue_cr"


def _district_breakdown_row(d: dict):
    return {
        "name": d.get("name"),
        "division": d.get("division"),
        "revenue_cr": d.get("revenue_cr"),
        "target_cr": d.get("target_cr"),
        "achievement": _pct(d.get("revenue_cr") or 0, d.get("target_cr") or 0),
        "registrations": d.get("registrations"),
        "pendency": d.get("pendency"),
        "risk_index": d.get("risk_index"),
        "sla_compliance": d.get("sla_compliance"),
        "online_share": d.get("online_share"),
        "tier1": d.get("tier1", False),
    }


def _sro_breakdown_row(s: dict):
    return {
        "name": s.get("name"),
        "code": s.get("code"),
        "district": s.get("district"),
        "division": s.get("division"),
        "utilisation": s.get("utilisation"),
        "wait_p50": s.get("wait_p50"),
        "backlog": s.get("backlog"),
        "completion_rate": s.get("completion_rate"),
        "first_time_right": s.get("first_time_right"),
        "staff": s.get("staff"),
    }


def _run_rate(rev: float, tgt: float, n_months: int):
    monthly_pace = rev / max(n_months or 12, 1)
    remaining_target = max(tgt - rev, 0)
    return {
        "monthly_pace_cr": round(monthly_pace, 1),
        "projected_fy_cr": round(monthly_pace * 12, 0),
        "gap_to_target_cr": round(remaining_target, 0),
        "months_to_close": round(remaining_target / monthly_pace, 1) if monthly_pace else None,
    }


def _breadcrumb(level: str, key: str, sro: dict | None = None, district_row: dict | None = None):
    items = [{"level": "state", "key": "Maharashtra"}]
    if level == "state":
        return items
    if level == "division":
        items.append({"level": "division", "key": key})
        return items
    if level == "district":
        if district_row and district_row.get("division"):
            items.append({"level": "division", "key": district_row["division"]})
        items.append({"level": "district", "key": key})
        return items
    if level == "sro":
        if sro:
            if sro.get("division"):
                items.append({"level": "division", "key": sro["division"]})
            if sro.get("district"):
                items.append({"level": "district", "key": sro["district"]})
        items.append({"level": "sro", "key": key})
    return items


# ---------------- Module 1: Executive Command Centre ----------------
@router.get("/executive/overview")
async def executive_overview(
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
    fy: str | None = Query(None),
    compare: str | None = Query(None),
):
    require_perm(user, "executive", "read")
    scope = effective_scope(user, perspective)
    districts = await _districts(scope)
    await log_event(actor=user, action="view", resource="executive", meta={"scope": scope.get("role")})
    if not districts:
        return {
            "kpis": stamp_kpis(_empty_district_kpis(), KPI_CODES),
            "trend": [], "priority_actions": [], "geo": [], "divisions": [], "health": [],
            "league": [], "movers": [], "article_mix": [], "urban_rural": {},
            "run_rate": {}, "scope": scope, "fy": fy or "2025-26",
            "degraded": True,
            "degrade_reason": "District mart unavailable or empty for scope — analytics in read-path degrade mode.",
        }
    rev = sum(d["revenue_cr"] for d in districts)
    tgt = sum(d["target_cr"] for d in districts)
    doc = await db.revenue_series.find_one({"id": "statewide"}, {"_id": 0})
    raw_trend = [{"period": s["period"], "revenue": s.get("actual"), "target": s.get("target")}
                 for s in (doc or {}).get("series", []) if s["type"] == "actual"]
    trend = _filter_trend_fy(raw_trend, fy)
    ranked = sorted(districts, key=lambda d: _pct(d["revenue_cr"], d["target_cr"]))
    priority = []
    for d in ranked[:6]:
        priority.append({
            "id": f"prio-{d['name']}",
            "title": f"{d['name']}: revenue at {_pct(d['revenue_cr'], d['target_cr'])}% of target",
            "division": d["division"], "district": d["name"],
            "severity": "Critical" if _pct(d['revenue_cr'], d['target_cr']) < 90 else "High",
            "owner": "JDR " + d["name"], "metric": "Revenue Gap",
        })
    league = sorted([{
        "name": d["name"], "division": d["division"],
        "achievement": _pct(d["revenue_cr"], d["target_cr"]),
        "revenue_cr": d["revenue_cr"], "growth_yoy": d.get("growth_yoy", 0),
    } for d in districts], key=lambda x: -x["achievement"])
    movers = {
        "gainers": sorted(districts, key=lambda d: -d.get("growth_yoy", 0))[:5],
        "losers": sorted(districts, key=lambda d: d.get("growth_yoy", 0))[:5],
    }
    kpis = _kpis_from_districts(districts)
    return {
        "kpis": kpis, "trend": trend, "priority_actions": priority,
        "geo": [{"name": d["name"], "division": d["division"], "lat": d["lat"], "lng": d["lng"],
                 "revenue_cr": d["revenue_cr"], "achievement": _pct(d["revenue_cr"], d["target_cr"]),
                 "risk_index": d["risk_index"], "sla": d["sla_compliance"],
                 "registrations": d["registrations"], "tier1": d.get("tier1", False)} for d in districts],
        "divisions": _division_rollup(districts),
        "health": HEALTH_SYSTEMS,
        "league": league,
        "movers": {
            "gainers": [{"name": d["name"], "growth_yoy": d.get("growth_yoy", 0), "division": d.get("division")} for d in movers["gainers"]],
            "losers": [{"name": d["name"], "growth_yoy": d.get("growth_yoy", 0), "division": d.get("division")} for d in movers["losers"]],
        },
        "article_mix": _article_mix(rev),
        "urban_rural": _urban_rural(districts),
        "run_rate": _run_rate(rev, tgt, len(trend) or 12),
        "scope": scope,
        "fy": fy or "2025-26",
        "compare": compare,
    }


@router.get("/executive/drill/{level}/{key}")
async def executive_drill(
    level: str,
    key: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
    metric: str | None = Query(None),
    fy: str | None = Query(None),
    article: str | None = Query(None),
    period: str | None = Query(None),
    urbanRural: str | None = Query(None, alias="urbanRural"),
    system: str | None = Query(None),
    peer: str | None = Query(None),
):
    """Geo ladder state → division → district → sro, with metric and slice filters."""
    require_perm(user, "executive", "read")
    if level not in ("state", "division", "district", "sro"):
        raise HTTPException(400, "level must be state|division|district|sro")
    scope = effective_scope(user, perspective)
    all_districts = await _districts(scope)
    all_sros = await _sros(scope)
    locked_role = scope.get("role")
    sro_doc = None
    district_row = next((d for d in all_districts if d.get("name") == key), None)

    scoped = list(all_districts)
    if level == "division":
        scoped = [d for d in scoped if d.get("division") == key]
    elif level == "district":
        scoped = [d for d in scoped if d.get("name") == key]
    elif level == "sro":
        sro_doc = next((s for s in all_sros if s.get("code") == key), None)
        if not sro_doc and locked_role not in ("DIG", "JDR", "SRO"):
            sro_doc = await db.sros.find_one({"code": key}, {"_id": 0})
        dist_name = (sro_doc or {}).get("district")
        scoped = [d for d in scoped if d.get("name") == dist_name] if dist_name else scoped

    if locked_role in ("DIG", "JDR", "SRO") and level != "state":
        if level == "division" and scope.get("division") and key != scope.get("division"):
            raise UnauthorizedScope(
                "Division is outside your jurisdiction",
                extra={"requested": key, "allowed": scope.get("division")},
            ).to_http()
        if level == "district" and not scoped:
            raise UnauthorizedScope(
                "District is outside your jurisdiction",
                extra={"requested": key},
            ).to_http()
        if level == "sro" and not any(s.get("code") == key for s in all_sros):
            raise UnauthorizedScope(
                "Office is outside your jurisdiction",
                extra={"requested": key},
            ).to_http()

    if urbanRural == "urban":
        scoped = [d for d in scoped if d.get("tier1")]
    elif urbanRural == "rural":
        scoped = [d for d in scoped if not d.get("tier1")]

    scale = 1.0
    if article:
        scale *= ARTICLE_SHARE.get(article, 1.0)

    statewide_rev = sum(d.get("revenue_cr") or 0 for d in all_districts) or 1
    scoped_rev = sum(d.get("revenue_cr") or 0 for d in scoped)
    geo_share = (scoped_rev / statewide_rev) if statewide_rev else 1.0

    kpis = _kpis_from_districts(scoped, scale=scale / 12.0 if period else scale)
    if system and (metric or "").startswith("SYS"):
        hit = next((h for h in HEALTH_SYSTEMS if h["name"] == system), None)
        if hit:
            raw = {k: v for k, v in kpis.items() if not str(k).startswith("_")}
            raw["availability"] = hit["value"]
            kpis = stamp_kpis(raw, KPI_CODES)

    doc = await db.revenue_series.find_one({"id": "statewide"}, {"_id": 0})
    raw_trend = [{"period": s["period"], "revenue": s.get("actual"), "target": s.get("target")}
                 for s in (doc or {}).get("series", []) if s["type"] == "actual"]
    trend = _scale_trend(_filter_trend_fy(raw_trend, fy), geo_share * scale)
    if period:
        for p in trend:
            p["highlighted"] = p.get("period") == period

    rank_key = _metric_rank_key(metric)
    districts_out = []
    sros_out = []
    breakdown = []
    next_level = "division"
    txns = None

    if level == "state":
        next_level = "division"
        breakdown = _division_rollup(scoped)
        for row in breakdown:
            row["name"] = row["division"]
        breakdown = sorted(breakdown, key=lambda r: -(r.get(rank_key) or r.get("revenue_cr") or 0))
        districts_out = [_district_breakdown_row(d) for d in scoped]
    elif level == "division":
        next_level = "district"
        breakdown = sorted(
            [_district_breakdown_row(d) for d in scoped],
            key=lambda r: -(r.get(rank_key) or 0),
        )
        districts_out = breakdown
    elif level == "district":
        next_level = "sro"
        sros_out = [_sro_breakdown_row(s) for s in all_sros if s.get("district") == key]
        sros_out = sorted(sros_out, key=lambda r: -(r.get("utilisation") or 0))
        breakdown = sros_out
    else:
        next_level = "transaction"
        sros_out = [_sro_breakdown_row(sro_doc)] if sro_doc else []
        breakdown = sros_out
        art = article or "Sale"
        txns = [
            {"id": f"TX-{key}-{i}", "article": art if i % 2 else "Lease",
             "duty": round(12.5 * i, 1), "status": "Completed"}
            for i in range(1, 8)
        ]

    tgt = sum(d.get("target_cr") or 0 for d in scoped) * scale
    rev = scoped_rev * scale
    return {
        "level": level,
        "key": key,
        "metric": metric,
        "fy": fy or "2025-26",
        "slices": {"article": article, "period": period, "urbanRural": urbanRural, "system": system, "peer": peer},
        "breadcrumb": _breadcrumb(level, key, sro_doc, district_row),
        "kpis": kpis,
        "breakdown": breakdown,
        "next_level": next_level,
        "trend": trend,
        "article_mix": _article_mix(rev, article),
        "urban_rural": _urban_rural(scoped),
        "health": [{**h, "selected": h["name"] == system} for h in HEALTH_SYSTEMS],
        "run_rate": _run_rate(rev, tgt, len(trend) or 12),
        "districts": districts_out,
        "sros": sros_out,
        "sro": sro_doc,
        "transactions_sample": txns,
        "peer": peer,
    }


@router.get("/executive/digest")
async def executive_digest(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "executive", "read")
    scope = effective_scope(user, perspective)
    districts = await _districts(scope)
    rev = sum(d["revenue_cr"] for d in districts) if districts else 0
    tgt = sum(d["target_cr"] for d in districts) if districts else 0
    worst = sorted(districts, key=lambda d: _pct(d["revenue_cr"], d["target_cr"]))[:3]
    return {
        "as_of": datetime.now(timezone.utc).isoformat(),
        "headline": f"Achievement {_pct(rev, tgt)}% of target across {len(districts)} districts",
        "revenue_cr": round(rev, 0),
        "target_cr": round(tgt, 0),
        "watchlist": [{"name": d["name"], "division": d.get("division"), "achievement": _pct(d["revenue_cr"], d["target_cr"])} for d in worst],
        "actions_due": await db.cases.count_documents({"status": {"$in": ["Open", "Assigned", "Escalated"]}}),
    }


def _division_rollup(districts):
    agg = {}
    for d in districts:
        a = agg.setdefault(d["division"], {"division": d["division"], "revenue_cr": 0,
                                           "target_cr": 0, "registrations": 0, "risk": 0, "n": 0})
        a["revenue_cr"] += d["revenue_cr"]; a["target_cr"] += d["target_cr"]
        a["registrations"] += d["registrations"]; a["risk"] += d["risk_index"]; a["n"] += 1
    out = []
    for a in agg.values():
        out.append({"division": a["division"], "revenue_cr": round(a["revenue_cr"], 0),
                    "target_cr": round(a["target_cr"], 0),
                    "achievement": _pct(a["revenue_cr"], a["target_cr"]),
                    "registrations": a["registrations"], "risk": round(a["risk"] / a["n"], 1)})
    return sorted(out, key=lambda x: -x["revenue_cr"])


# ---------------- Module 2: Revenue Forecasting ----------------
@router.get("/forecast/overview")
async def forecast_overview(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "forecast", "read")
    scope = effective_scope(user, perspective)
    doc = await db.revenue_series.find_one({"id": "statewide"}, {"_id": 0})
    series = doc["series"]
    actuals = [s for s in series if s["type"] == "actual"]
    ytd = round(sum(s.get("actual", 0) for s in actuals[-12:]), 0)
    fy_forecast = round(sum(s.get("forecast", 0) for s in series if s["type"] == "forecast"), 0)
    target = round(sum(s.get("target", 0) for s in actuals[-12:]), 0)
    drivers = [
        {"name": "Base (Last FY)", "value": round(ytd * 0.9, 0), "type": "base"},
        {"name": "Volume Growth", "value": round(ytd * 0.06, 0), "type": "pos"},
        {"name": "Price / ASR", "value": round(ytd * 0.05, 0), "type": "pos"},
        {"name": "Instrument Mix", "value": round(ytd * 0.02, 0), "type": "pos"},
        {"name": "Concession Impact", "value": -round(ytd * 0.03, 0), "type": "neg"},
        {"name": "Seasonality", "value": -round(ytd * 0.02, 0), "type": "neg"},
        {"name": "FY Forecast", "value": fy_forecast, "type": "total"},
    ]
    districts = await _districts(scope)
    dist_forecast = sorted([{
        "district": d["name"], "division": d["division"],
        "revenue_cr": d["revenue_cr"], "forecast_cr": round(d["revenue_cr"] * (1 + d["growth_yoy"] / 100), 1),
        "growth": d["growth_yoy"],
        "target_prob": round(min(max(50 + d["growth_yoy"] * 2, 5), 98), 0),
    } for d in districts], key=lambda x: -x["forecast_cr"])
    accuracy = {"wape": 4.2, "mae": round(ytd * 0.03, 0), "rmse": round(ytd * 0.045, 0), "bias": -1.1}
    acc_series = [{"period": s["period"], "actual": s.get("actual"),
                   "predicted": round(s.get("actual", 0) * (1 + ((i % 5) - 2) / 100), 1)}
                  for i, s in enumerate(series) if s["type"] == "actual"][-12:]
    alerts = [
        {"title": "Konkan run-rate below target pace", "lead_days": 21, "severity": "High",
         "recommendation": "Accelerate high-value commercial registrations audit"},
        {"title": "Concession spike detected in Pune Division", "lead_days": 12, "severity": "Medium",
         "recommendation": "Review concession eligibility for last 30 days"},
        {"title": "Instrument-mix shift toward lower-duty articles", "lead_days": 30, "severity": "Medium",
         "recommendation": "Investigate structured splitting patterns"},
    ]
    return {
        "kpis": {"revenue_ytd": ytd, "fy_forecast": fy_forecast, "target": target,
                 "achievement": _pct(ytd, target), "expected_gap": round(target - fy_forecast, 0),
                 "target_probability": 71, "accuracy": accuracy["wape"], "risk_level": "Moderate"},
        "series": series, "drivers": drivers, "district_forecast": dist_forecast,
        "accuracy": accuracy, "accuracy_series": acc_series, "alerts": alerts,
        "scope": scope,
        "models": [{"name": "Baseline Seasonal", "wape": 5.1, "status": "challenger"},
                   {"name": "Ensemble v2", "wape": 4.2, "status": "champion"}],
        "horizons": ["monthly", "quarterly", "annual"],
    }


class ScenarioInput(BaseModel):
    duty_rate_change: float = 0.0
    market_growth: float = 0.0
    volume_change: float = 0.0
    online_shift: float = 0.0


@router.post("/forecast/scenario")
async def forecast_scenario(body: ScenarioInput, user=Depends(get_current_user)):
    doc = await db.revenue_series.find_one({"id": "statewide"}, {"_id": 0})
    forecast = [s for s in doc["series"] if s["type"] == "forecast"]
    factor = (1 + body.duty_rate_change / 100) * (1 + body.market_growth / 100) * \
             (1 + body.volume_change / 100) * (1 + body.online_shift / 200)
    base_total = round(sum(s["forecast"] for s in forecast), 0)
    scenario = [{"period": s["period"], "base": s["forecast"],
                 "scenario": round(s["forecast"] * factor, 1)} for s in forecast]
    scen_total = round(base_total * factor, 0)
    tornado = [
        {"driver": "Duty Rate", "impact": round(base_total * body.duty_rate_change / 100, 0)},
        {"driver": "Market Growth", "impact": round(base_total * body.market_growth / 100, 0)},
        {"driver": "Volume", "impact": round(base_total * body.volume_change / 100, 0)},
        {"driver": "Online Shift", "impact": round(base_total * body.online_shift / 200, 0)},
    ]
    return {"base_total": base_total, "scenario_total": scen_total,
            "delta": round(scen_total - base_total, 0),
            "delta_pct": _pct(scen_total - base_total, base_total),
            "series": scenario, "tornado": tornado,
            "target_probability": round(min(max(71 + (scen_total - base_total) / base_total * 100, 3), 99), 0)}


# ---------------- Module 3: Undervaluation Risk ----------------
@router.get("/risk/overview")
async def risk_overview(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "risk", "read")
    scope = effective_scope(user, perspective)
    cases = filter_by_district_field(await db.risk_cases.find({}, {"_id": 0}).to_list(500), scope, "district")
    districts = await _districts(scope)
    total_exposure = round(sum(c["exposure_lakh"] for c in cases), 1)
    high = [c for c in cases if c["risk_score"] >= 80]
    hist = [0] * 10
    for c in cases:
        hist[min(int(c["risk_score"] // 10), 9)] += 1
    histogram = [{"bucket": f"{i*10}-{i*10+10}", "count": hist[i]} for i in range(10)]
    reason_count = {}
    for c in cases:
        reason_count[c["primary_reason"]] = reason_count.get(c["primary_reason"], 0) + 1
    pareto = sorted([{"reason": k, "count": v} for k, v in reason_count.items()],
                    key=lambda x: -x["count"])
    heat = [{"name": d["name"], "division": d["division"], "lat": d["lat"], "lng": d["lng"],
             "risk_index": d["risk_index"],
             "cases": len([c for c in cases if c["district"] == d["name"]])} for d in districts]
    funnel = [
        {"stage": "Transactions Screened", "count": 1250000},
        {"stage": "Rule Flags", "count": 48000},
        {"stage": "Statistical Anomalies", "count": 12500},
        {"stage": "ML High-Risk", "count": 3200},
        {"stage": "Officer Review Queue", "count": len(cases)},
        {"stage": "Confirmed Leakage", "count": len([c for c in cases if c["status"] == "Confirmed"])},
    ]
    leakage = [
        {"name": "Undervaluation", "value": round(total_exposure * 0.42, 1)},
        {"name": "Misclassification", "value": round(total_exposure * 0.21, 1)},
        {"name": "Excess Concession", "value": round(total_exposure * 0.16, 1)},
        {"name": "Correction Abuse", "value": round(total_exposure * 0.12, 1)},
        {"name": "Structured Splits", "value": round(total_exposure * 0.09, 1)},
    ]
    return {
        "kpis": {"screened": 1250000, "high_risk_cases": len(high),
                 "reviewable_exposure_cr": round(total_exposure / 100, 1),
                 "high_risk_precision": 78.4, "avg_review_days": 3.6,
                 "false_positive_rate": 14.2, "confirmed_cases": len([c for c in cases if c["status"] == "Confirmed"])},
        "histogram": histogram, "pareto": pareto, "heat": heat,
        "funnel": funnel, "leakage": leakage,
    }


@router.get("/risk/cases")
async def risk_cases(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "risk", "read")
    scope = effective_scope(user, perspective)
    cases = filter_by_district_field(await db.risk_cases.find({}, {"_id": 0}).sort("risk_score", -1).to_list(500), scope, "district")
    from risk_net import mask_risk_case  # late import: risk_net imports analytics._pct
    return [mask_risk_case(c, user.get("role")) for c in cases]


@router.get("/risk/cases/{case_id}")
async def risk_case_detail(case_id: str, user=Depends(get_current_user)):
    require_perm(user, "risk", "read")
    c = await db.risk_cases.find_one({"id": case_id}, {"_id": 0})
    if not c:
        # try case_id field variants
        c = await db.risk_cases.find_one({"$or": [{"id": case_id}, {"case_id": case_id}]}, {"_id": 0})
    if not c:
        raise HTTPException(404, "Case not found")
    await log_event(actor=user, action="view", resource="risk_case", resource_id=case_id)
    return {
        **c,
        "explainability": {
            "top_reasons": [c.get("primary_reason", "Undervaluation"), "ASR gap", "Peer outlier"],
            "feature_weights": [
                {"feature": "ASR vs declared", "weight": 0.38},
                {"feature": "Peer P5 gap", "weight": 0.27},
                {"feature": "Article risk prior", "weight": 0.18},
                {"feature": "Party history", "weight": 0.17},
            ],
            "model_version": "risk-rules-v1.2",
            "confidence_calibrated": c.get("confidence", 0.7),
        },
        "comps": [
            {"id": "CMP-1", "rate": round(c.get("asr_rate", 100) * 0.95, 0), "distance_m": 120},
            {"id": "CMP-2", "rate": round(c.get("asr_rate", 100) * 1.05, 0), "distance_m": 340},
        ],
        "disclaimer": "Analytical lead only — not an official finding.",
    }


# ---------------- Module 4: Fraud Network ----------------
@router.get("/fraud/overview")
async def fraud_overview(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "fraud", "read")
    scope = effective_scope(user, perspective)
    nets = filter_by_district_field(await db.fraud_networks.find({}, {"_id": 0, "nodes": 0, "edges": 0}).to_list(100), scope, "district")
    districts = await _districts(scope)
    exposure = round(sum(n["exposure_lakh"] for n in nets), 1)
    top = sorted(nets, key=lambda n: -n["risk_score"])[:8]
    if user.get("role") != "IGR-HQ":
        top = [{**n, "name": n.get("network_id") or n.get("id")} for n in top]
    trend = [{"month": MONTHS[i], "leads": 8 + (i % 5) * 3, "confirmed": 2 + (i % 3)} for i in range(12)]
    drivers = [
        {"name": "Shared Identifiers", "value": 28},
        {"name": "Cyclical Transfers", "value": 22},
        {"name": "Witness Concentration", "value": 19},
        {"name": "Rapid Re-sale", "value": 16},
        {"name": "Cross-Office Links", "value": 15},
    ]
    heat = [{"name": d["name"], "division": d["division"], "lat": d["lat"], "lng": d["lng"],
             "networks": len([n for n in nets if n["district"] == d["name"]]),
             "risk_index": d["risk_index"]} for d in districts]
    return {
        "kpis": {"active_leads": len(nets),
                 "critical": len([n for n in nets if n["severity"] == "Critical"]),
                 "cross_district": len([n for n in nets if n["cross_district"]]),
                 "parties_connected": sum(n["parties"] for n in nets),
                 "properties_connected": sum(n["properties"] for n in nets),
                 "exposure_cr": round(exposure / 100, 1),
                 "conversion_rate": 34.5, "false_network_rate": 11.8},
        "top_networks": top, "trend": trend, "drivers": drivers, "heat": heat,
    }


@router.get("/fraud/network/{network_id}")
async def fraud_network(network_id: str, user=Depends(get_current_user)):
    require_perm(user, "fraud", "read")
    net = await db.fraud_networks.find_one({"network_id": network_id}, {"_id": 0})
    if not net:
        raise HTTPException(status_code=404, detail="Network not found")
    from risk_net import mask_network  # late import: risk_net imports analytics._pct
    return mask_network(net, user.get("role"))


# ---------------- Module 5: Office Performance ----------------
@router.get("/office/overview")
async def office_overview(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "office", "read")
    scope = effective_scope(user, perspective)
    sros = await _sros(scope)
    districts = await _districts(scope)
    if not sros:
        return {"kpis": {}, "demand_series": [], "hourly": [], "overloaded": [], "capacity_map": [], "scope": scope}
    avg_wait = round(sum(s["wait_p50"] for s in sros) / len(sros), 0)
    total_cap = sum(s["capacity"] for s in sros)
    total_demand = sum(s["demand"] for s in sros)
    demand_series = [{"day": d, "arrivals": 900 + (i % 7) * 120, "capacity": 1100}
                     for i, d in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"])]
    hourly = [{"hour": f"{h}:00", "wait": max(5, round(10 + 30 * abs((h - 12) < 3) + (h % 4) * 8, 0)),
               "queue": max(0, round(4 + (h % 5) * 6, 0))} for h in range(10, 18)]
    overloaded = sorted([s for s in sros if s["utilisation"] > 100],
                        key=lambda s: -s["utilisation"])[:10]
    capacity_map = [{"name": d["name"], "division": d["division"], "lat": d["lat"], "lng": d["lng"],
                     "avg_wait": d["avg_wait_min"], "csat": d["csat"],
                     "sros": len([s for s in sros if s["district"] == d["name"]])} for d in districts]
    return {
        "kpis": {"total_sros": len(sros), "avg_wait_min": avg_wait,
                 "capacity_utilisation": _pct(total_demand, total_cap),
                 "first_time_right": round(sum(s["first_time_right"] for s in sros) / len(sros), 1),
                 "completion_rate": round(sum(s["completion_rate"] for s in sros) / len(sros), 1),
                 "backlog": sum(s["backlog"] for s in sros),
                 "overloaded_offices": len([s for s in sros if s["utilisation"] > 100]),
                 "no_show_rate": round(sum(s["no_show_rate"] for s in sros) / len(sros), 1)},
        "demand_series": demand_series, "hourly": hourly,
        "overloaded": overloaded, "capacity_map": capacity_map,
        "scope": scope,
        "recommendations": [
            {"sro": s["code"], "action": "Add 2 staff", "expected_wait_drop_pct": 18}
            for s in overloaded[:3]
        ],
    }


@router.get("/office/sros")
async def office_sros(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "office", "read")
    scope = effective_scope(user, perspective)
    return await _sros(scope)


class StaffSim(BaseModel):
    sro_code: str
    added_staff: int = 0
    added_counters: int = 0


@router.post("/office/simulate")
async def office_simulate(body: StaffSim, user=Depends(get_current_user)):
    s = await db.sros.find_one({"code": body.sro_code}, {"_id": 0})
    if not s:
        raise HTTPException(status_code=404, detail="SRO not found")
    new_staff = s["staff"] + body.added_staff
    factor = s["staff"] / max(new_staff, 1)
    new_wait_p50 = round(s["wait_p50"] * factor * (1 - 0.05 * body.added_counters), 0)
    new_wait_p90 = round(s["wait_p90"] * factor * (1 - 0.05 * body.added_counters), 0)
    new_util = round(s["utilisation"] * factor, 1)
    return {
        "sro": s["code"], "name": s["name"],
        "before": {"staff": s["staff"], "wait_p50": s["wait_p50"], "wait_p90": s["wait_p90"],
                   "utilisation": s["utilisation"]},
        "after": {"staff": new_staff, "wait_p50": max(3, new_wait_p50),
                  "wait_p90": max(6, new_wait_p90), "utilisation": new_util},
        "wait_reduction_pct": _pct(s["wait_p50"] - max(3, new_wait_p50), s["wait_p50"]),
    }


# ---------------- Module 6: Refund & Adjudication ----------------
@router.get("/refund/overview")
async def refund_overview(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "refund", "read")
    scope = effective_scope(user, perspective)
    cases = filter_by_district_field(await db.refund_cases.find({}, {"_id": 0}).to_list(500), scope, "district")
    pending = [c for c in cases if c["status"] == "Pending"]
    districts = await _districts(scope)
    if not cases:
        return {"kpis": {}, "ageing": [], "funnel": [], "sla_dist": [], "pendency_map": [], "trend": [], "scope": scope}
    ageing = [
        {"bucket": "0-30d", "count": len([c for c in pending if c["age_days"] <= 30])},
        {"bucket": "31-60d", "count": len([c for c in pending if 30 < c["age_days"] <= 60])},
        {"bucket": "61-90d", "count": len([c for c in pending if 60 < c["age_days"] <= 90])},
        {"bucket": ">90d", "count": len([c for c in pending if c["age_days"] > 90])},
    ]
    stages = ["Intake", "Scrutiny", "Clarification", "Approval", "Payment"]
    funnel = [{"stage": st, "count": len([c for c in cases if c["stage"] == st])} for st in stages]
    sla_dist = [{"status": s, "count": len([c for c in cases if c["sla_status"] == s])}
                for s in ["On Track", "At Risk", "Breached"]]
    pendency_map = [{"name": d["name"], "division": d["division"], "lat": d["lat"], "lng": d["lng"],
                     "pending": len([c for c in pending if c["district"] == d["name"]]),
                     "amount": round(sum(c["amount_lakh"] for c in pending if c["district"] == d["name"]), 1)}
                    for d in districts]
    trend = [{"month": MONTHS[i], "received": 180 + (i % 6) * 25, "disposed": 160 + (i % 5) * 30}
             for i in range(12)]
    return {
        "kpis": {"pending_cases": len(pending),
                 "pending_amount_cr": round(sum(c["amount_lakh"] for c in pending) / 100, 2),
                 "sla_compliance": _pct(len([c for c in cases if c["sla_status"] == "On Track"]), len(cases)),
                 "over_90_days": len([c for c in pending if c["age_days"] > 90]),
                 "avg_disposal_days": round(sum(c["age_days"] for c in cases) / len(cases), 0),
                 "approved_unpaid_cr": round(sum(c["amount_lakh"] for c in cases if c["status"] == "Approved") / 100, 2),
                 "breach_rate": _pct(len([c for c in cases if c["sla_status"] == "Breached"]), len(cases))},
        "ageing": ageing, "funnel": funnel, "sla_dist": sla_dist,
        "pendency_map": pendency_map, "trend": trend,
    }


@router.get("/refund/cases")
async def refund_cases(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "refund", "read")
    scope = effective_scope(user, perspective)
    return filter_by_district_field(await db.refund_cases.find({}, {"_id": 0}).sort("age_days", -1).to_list(500), scope, "district")


@router.get("/citizen/overview")
async def citizen_overview(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "citizen", "read")
    scope = effective_scope(user, perspective)
    doc = await db.citizen_journey.find_one({"id": "statewide"}, {"_id": 0})
    funnel = doc["funnel"]
    start = funnel[0]["count"]
    end = funnel[-1]["count"]
    return {
        "kpis": {"journey_starts": start, "completion_rate": _pct(end, start),
                 "abandonment_rate": round(100 - _pct(end, start), 1),
                 "first_time_right": 81.3, "avg_journey_days": 6.4,
                 "digital_completion": 68.7, "effort_index": 2.9, "csat": 4.1, "nps": 32},
        "funnel": funnel, "frictions": doc["frictions"], "csat_trend": doc["csat_trend"],
        "call_drivers": doc["call_drivers"], "languages": doc["languages"],
        "scope": scope,
        "cohorts": [
            {"segment": "First-time", "completion": 64, "csat": 3.9},
            {"segment": "Repeat", "completion": 81, "csat": 4.3},
        ],
        "hotspots": [{"district": "Pune", "complaints": 128}, {"district": "Thane", "complaints": 96}],
    }


@router.get("/asr/overview")
async def asr_overview(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "asr", "read")
    scope = effective_scope(user, perspective)
    zones = filter_by_district_field(await db.asr_zones.find({}, {"_id": 0}).to_list(200), scope, "district")
    districts = await _districts(scope)
    if not zones:
        return {"kpis": {}, "scatter": [], "align_map": [], "appreciation": [], "scope": scope}
    revise_up = [z for z in zones if z["recommendation"] == "Revise Up"]
    scatter = [{"zone": z["zone_code"], "asr": z["current_asr"], "market": z["market_rate"],
                "divergence": z["divergence_pct"], "transactions": z["transactions"]} for z in zones]
    align_map = [{"name": d["name"], "division": d["division"], "lat": d["lat"], "lng": d["lng"],
                  "divergence": round(sum(z["divergence_pct"] for z in zones if z["district"] == d["name"]) /
                                      max(len([z for z in zones if z["district"] == d["name"]]), 1), 1),
                  "zones": len([z for z in zones if z["district"] == d["name"]])} for d in districts]
    appreciation = [{"month": MONTHS[i], "index": round(100 + i * 1.4 + (i % 3) * 0.8, 1)} for i in range(12)]
    return {
        "kpis": {"total_zones": len(zones),
                 "avg_divergence": round(sum(z["divergence_pct"] for z in zones) / len(zones), 1),
                 "revise_up": len(revise_up),
                 "revise_down": len([z for z in zones if z["recommendation"] == "Revise Down"]),
                 "avg_appreciation": round(sum(z["appreciation_1y"] for z in zones) / len(zones), 1),
                 "total_transactions": sum(z["transactions"] for z in zones),
                 "avg_confidence": round(sum(z["confidence"] for z in zones) / len(zones), 0)},
        "scatter": scatter, "align_map": align_map, "appreciation": appreciation,
        "scope": scope,
        "proposals": [{"zone": z["zone_code"], "recommendation": z["recommendation"], "divergence": z["divergence_pct"]}
                      for z in revise_up[:10]],
    }


@router.get("/asr/zones")
async def asr_zones(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "asr", "read")
    scope = effective_scope(user, perspective)
    return filter_by_district_field(await db.asr_zones.find({}, {"_id": 0}).sort("divergence_pct", -1).to_list(200), scope, "district")


class AsrSim(BaseModel):
    zone_code: str
    proposed_change_pct: float = 0.0


@router.post("/asr/simulate")
async def asr_simulate(body: AsrSim, user=Depends(get_current_user)):
    z = await db.asr_zones.find_one({"zone_code": body.zone_code}, {"_id": 0})
    if not z:
        raise HTTPException(status_code=404, detail="Zone not found")
    new_asr = round(z["current_asr"] * (1 + body.proposed_change_pct / 100), 0)
    new_div = round((z["market_rate"] - new_asr) / new_asr * 100, 1)
    revenue_impact = round(z["transactions"] * (new_asr - z["current_asr"]) * 0.06 / 100000, 2)
    return {
        "zone": z["zone_code"], "district": z["district"],
        "current_asr": z["current_asr"], "proposed_asr": new_asr,
        "market_rate": z["market_rate"],
        "old_divergence": z["divergence_pct"], "new_divergence": new_div,
        "revenue_impact_lakh": revenue_impact,
        "transactions_affected": z["transactions"],
        "alignment_improved": abs(new_div) < abs(z["divergence_pct"]),
    }
