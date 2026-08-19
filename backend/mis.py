"""Filterable MIS registration-fact mart — 32 screenshot KPIs."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from fastapi import APIRouter, Depends, Query
from auth import get_current_user
from db import db
from config.kpi_governance import collision_tile_meta
from metrics import stamp_kpis
from rbac import effective_scope, filter_sros, parse_perspective, require_perm
from sro_scope import sro_option_rows
from seed import HIGH_VALUE_INR, SLOTS

mis_router = APIRouter(prefix="/api", tags=["mis"])

INR_CR = 10_000_000.0

WORKSPACE_IDS = {
    2: {"REV-08", "REV-07", "REG-17", "REG-18"},
    3: {"REG-11", "REG-03", "REG-12", "REG-13", "PEAK-01", "REG-05"},
    4: {"REV-08", "SRO-REV", "SRO-GROWTH", "SRO-LOW"},
    5: {"PEN-01", "SRV-03", "REG-15"},
    6: {"SRV-11", "SRV-04", "SRV-10", "SRV-06"},
    7: {"CAP-09", "CAP-02"},
    8: {"RSK-01", "RSK-02", "RSK-04", "RSK-13", "RSK-14"},
    9: {"REG-16", "REG-03", "REG-14"},
    11: {"RSK-12", "RSK-15"},
    12: {"PAY-01", "PAY-02", "PAY-04", "PAY-05", "PAY-06"},
    14: {"DQA-07"},
}

KPI_ITEMS = [
    {
        "section": "registration", "title": "Registration",
        "id": "REV-08", "objective": "Revenue Performance Monitoring",
        "kpi": "Registration Revenue vs Target (%)", "unit": "%",
        "related": ["stamp_duty_cr", "reg_fee_cr", "cess_cr", "target_cr"],
        "workspace_id": 2,
        "filters": ["district", "sro", "month", "quarter", "propertyType"],
    },
    {
        "section": "registration", "title": "Registration",
        "id": "REV-07", "objective": "Comparison over Years",
        "kpi": "Revenue viz-a-viz years", "unit": "₹ Cr",
        "related": ["revenue_by_fy"], "workspace_id": 2,
        "filters": ["district", "month", "quarter", "documentType"],
    },
    {
        "section": "registration", "title": "Registration",
        "id": "SRO-REV", "objective": "High contributing areas",
        "kpi": "Top 10 revenue SROs", "unit": "₹ Cr",
        "related": ["sro_revenue_top10"], "workspace_id": 4,
        "filters": ["district", "sro", "month", "year"],
    },
    {
        "section": "registration", "title": "Registration",
        "id": "SRO-GROWTH", "objective": "High growth",
        "kpi": "Top 10 SRO growth", "unit": "%",
        "related": ["sro_growth_top10"], "workspace_id": 4,
        "filters": ["district", "sro", "year"],
    },
    {
        "section": "registration", "title": "Registration",
        "id": "SRO-LOW", "objective": "Low performing offices",
        "kpi": "Achievement % by office (lowest)", "unit": "%",
        "related": ["sro_achievement_low10"], "workspace_id": 4,
        "filters": ["district", "sro", "month", "quarter", "fy"],
    },
    {
        "section": "registration", "title": "Registration",
        "id": "REG-11", "objective": "Volume trend",
        "kpi": "Registrations over time", "unit": "count",
        "related": ["volume_series"], "workspace_id": 3,
        "filters": ["district", "sro", "propertyType", "date"],
    },
    {
        "section": "performance", "title": "Performance",
        "id": "SRV-11", "objective": "Citizen service delivery",
        "kpi": "Avg registration completion time", "unit": "hours",
        "related": ["completion_hours"], "workspace_id": 6,
        "filters": ["district", "sro", "serviceType"],
    },
    {
        "section": "performance", "title": "Performance",
        "id": "PEN-01", "objective": "Pendency",
        "kpi": "Pending count", "unit": "count",
        "related": ["ageing"], "workspace_id": 5,
        "filters": ["district", "sro", "ageBucket", "officer"],
    },
    {
        "section": "performance", "title": "Performance",
        "id": "SRV-03", "objective": "SLA",
        "kpi": "% within SLA", "unit": "%",
        "related": ["sla_ok"], "workspace_id": 5,
        "filters": ["sro", "district", "serviceType"],
    },
    {
        "section": "performance", "title": "Performance",
        "id": "REG-15", "objective": "Document rejection",
        "kpi": "Rejection rate %", "unit": "%",
        "related": ["rejection_reasons"], "workspace_id": 5,
        "filters": ["district", "sro", "documentType", "reason"],
    },
    {
        "section": "performance", "title": "Performance",
        "id": "SRV-04", "objective": "Citizen experience",
        "kpi": "Avg waiting time", "unit": "min",
        "related": ["wait_by_slot"], "workspace_id": 6,
        "filters": ["sro", "slot", "district"],
    },
    {
        "section": "performance", "title": "Performance",
        "id": "SRV-10", "objective": "Online adoption",
        "kpi": "% online", "unit": "%",
        "related": ["online_count"], "workspace_id": 6,
        "filters": ["district", "serviceType", "propertyType"],
    },
    {
        "section": "performance", "title": "Performance",
        "id": "SRV-06", "objective": "Appointment utilisation",
        "kpi": "Slot utilisation %", "unit": "%",
        "related": ["wait_by_slot"], "workspace_id": 6,
        "filters": ["sro", "date", "slot"],
    },
    {
        "section": "performance", "title": "Performance",
        "id": "CAP-09", "objective": "Workforce productivity",
        "kpi": "Regs per officer", "unit": "count",
        "related": ["officer_table"], "workspace_id": 7,
        "filters": ["officer", "sro", "district"],
    },
    {
        "section": "performance", "title": "Performance",
        "id": "CAP-02", "objective": "Resource utilisation",
        "kpi": "Staff utilisation", "unit": "%",
        "related": ["sro_util"], "workspace_id": 7,
        "filters": ["district", "sro"],
    },
    {
        "section": "trends", "title": "Trends",
        "id": "REG-16", "objective": "Geographic demand",
        "kpi": "Density per area", "unit": "per 1k",
        "related": ["geo_density"], "workspace_id": 9,
        "filters": ["district", "block", "municipality"],
    },
    {
        "section": "trends", "title": "Trends",
        "id": "REG-03", "objective": "Property market",
        "kpi": "Avg property value registered", "unit": "₹ L",
        "related": ["avg_consideration"], "workspace_id": 3,
        "filters": ["district", "propertyType", "urbanRural"],
    },
    {
        "section": "trends", "title": "Trends",
        "id": "REG-12", "objective": "Joint ownership",
        "kpi": "% joint", "unit": "%",
        "related": ["joint_count"], "workspace_id": 3,
        "filters": ["district", "propertyType", "gender"],
    },
    {
        "section": "trends", "title": "Trends",
        "id": "REG-13", "objective": "Gender inclusion",
        "kpi": "% in women’s name", "unit": "%",
        "related": ["woman_count"], "workspace_id": 3,
        "filters": ["district", "propertyType", "ageGroup"],
    },
    {
        "section": "trends", "title": "Trends",
        "id": "RSK-14", "objective": "Encumbrance",
        "kpi": "Litigation/disputes", "unit": "count",
        "related": ["litigation"], "workspace_id": 8,
        "filters": ["district", "propertyType"],
    },
    {
        "section": "trends", "title": "Trends",
        "id": "REG-14", "objective": "Mutation",
        "kpi": "% mutated", "unit": "%",
        "related": ["mutated_count"], "workspace_id": 9,
        "filters": ["district", "sro", "landType"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "RSK-01", "objective": "Under-valuation",
        "kpi": "Count and value of suspected UV", "unit": "count",
        "related": ["uv_count", "uv_exposure_cr"], "workspace_id": 8,
        "filters": ["district", "sro", "propertyType", "date"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "RSK-02", "objective": "Under-valuation (value)",
        "kpi": "Suspected UV exposure", "unit": "₹ Cr",
        "related": ["uv_exposure_cr"], "workspace_id": 8,
        "filters": ["district", "sro", "propertyType", "date"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "RSK-12", "objective": "Audit",
        "kpi": "Audit objections outstanding", "unit": "count",
        "related": ["audit_open"], "workspace_id": 11,
        "filters": ["district", "sro", "auditYear"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "RSK-13", "objective": "Stamp duty compliance",
        "kpi": "Deficiency cases", "unit": "count",
        "related": ["deficiency"], "workspace_id": 8,
        "filters": ["district", "sro", "propertyType"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "RSK-04", "objective": "Fraud & risk",
        "kpi": "High-risk txns", "unit": "count",
        "related": ["high_risk"], "workspace_id": 8,
        "filters": ["district", "sro", "valueRange"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "DQA-07", "objective": "Data quality",
        "kpi": "Missing/incorrect %", "unit": "%",
        "related": ["missing_by_field"], "workspace_id": 14,
        "filters": ["district", "sro", "dataField"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "PEAK-01", "objective": "Seasonal demand",
        "kpi": "Peak periods", "unit": "count",
        "related": ["seasonal"], "workspace_id": 3,
        "filters": ["month", "quarter", "year"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "REG-17", "objective": "High-value tracking",
        "kpi": "Count and value above threshold", "unit": "count",
        "related": ["hv_count", "hv_value_cr"], "workspace_id": 2,
        "filters": ["district", "sro", "propertyType"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "REG-18", "objective": "High-value tracking (value)",
        "kpi": "High-value consideration", "unit": "₹ Cr",
        "related": ["hv_value_cr"], "workspace_id": 2,
        "filters": ["district", "sro", "propertyType"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "REG-05", "objective": "Rural vs urban",
        "kpi": "Revenue and registrations (urban/rural)", "unit": "%",
        "related": ["urban_regs", "rural_regs", "urban_rev_cr", "rural_rev_cr"],
        "workspace_id": 3,
        "filters": ["urbanRural", "district"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "RSK-15", "objective": "Inspection effectiveness",
        "kpi": "Additional revenue from inspections", "unit": "₹ Cr",
        "related": ["inspection_extra_cr"], "workspace_id": 11,
        "filters": ["district", "sro", "inspectionTeam"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "PAY-01", "objective": "Optional-doc defacement",
        "kpi": "Challan vs defaced", "unit": "₹ Cr",
        "related": ["challan_cr", "defaced_cr", "PAY-02"], "workspace_id": 12,
        "filters": ["district", "sro", "valueRange", "defaceStatus"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "PAY-02", "objective": "Optional-doc defacement (rate)",
        "kpi": "Defacement match rate", "unit": "%",
        "related": ["challan_cr", "defaced_cr"], "workspace_id": 12,
        "filters": ["district", "sro", "valueRange", "defaceStatus"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "PAY-04", "objective": "3-way recon",
        "kpi": "Duty paid vs bank vs defacement", "unit": "₹ Cr",
        "related": ["recon"], "workspace_id": 12,
        "filters": ["district", "sro", "valueRange", "date"],
    },
    {
        "section": "uv", "title": "Undervaluation, inspection, recovery",
        "id": "PAY-05", "objective": "3-way recon (gap)",
        "kpi": "Recon gap", "unit": "₹ Cr",
        "related": ["recon"], "workspace_id": 12,
        "filters": ["district", "sro", "valueRange", "date"],
    },
]


def _pct(a, b):
    return round(a / b * 100, 1) if b else 0.0


def _cr(v):
    return round((v or 0) / INR_CR, 4)


def _rev(d):
    return (d.get("stamp_duty") or 0) + (d.get("reg_fee") or 0) + (d.get("cess") or 0)


def _q(v: str | None) -> str | None:
    if v is None or v == "" or v == "all":
        return None
    return v


def rbac_match(scope: dict) -> dict:
    role = scope.get("role")
    match: dict[str, Any] = {}
    if role == "DIG" and scope.get("division"):
        match["division"] = scope["division"]
    elif role in ("JDR", "SRO") and scope.get("district"):
        match["district"] = scope["district"]
    if role == "SRO" and scope.get("office"):
        match["sro"] = scope["office"]
    return match


def query_match(
    scope: dict,
    fy=None, year=None, quarter=None, month=None, date=None,
    division=None, district=None, sro=None, urban_rural=None,
    block=None, municipality=None, document_type=None, property_type=None,
    land_type=None, service_type=None, officer=None, gender=None,
    age_group=None, slot=None, age_bucket=None, reason=None,
    value_range=None, deface_status=None, inspection_team=None,
    audit_year=None, data_field=None, sro_aliases=None,
) -> dict:
    m = rbac_match(scope)
    mapping = {
        "fy": fy, "year": year, "quarter": quarter, "month": month, "date": date,
        "division": division, "district": district,
        "urban_rural": urban_rural, "block": block, "municipality": municipality,
        "document_type": document_type, "property_type": property_type,
        "land_type": land_type, "service_type": service_type, "officer": officer,
        "gender": gender, "age_group": age_group, "slot": slot,
        "age_bucket": age_bucket, "reject_reason": reason,
        "value_range": value_range, "deface_status": deface_status,
        "inspection_team": inspection_team, "audit_year": audit_year,
    }
    for k, v in mapping.items():
        vv = _q(str(v) if v is not None else None)
        if vv is None:
            continue
        if k == "year":
            try:
                m[k] = int(vv)
            except ValueError:
                m[k] = vv
        else:
            m[k] = vv
    aliases = [a for a in (sro_aliases or ([sro] if sro else [])) if a]
    if aliases:
        if len(aliases) == 1:
            m["$or"] = [{"sro": aliases[0]}, {"sro_code": aliases[0]}]
        else:
            m["$or"] = [{"sro": {"$in": aliases}}, {"sro_code": {"$in": aliases}}]
    if _q(data_field):
        m["missing_fields"] = _q(data_field)
    return m


def _aggregate(docs: list[dict], slots: list[dict], sros: list[dict], fy: str | None) -> dict:
    stamp = fee = cess = target = 0.0
    cons = 0.0
    completed = rejected = pending = 0
    sla_ok = 0
    wait_sum = wait_n = 0
    hours_sum = hours_n = 0
    online = 0
    total = len(docs)
    joint = woman = mutated = 0
    uv_n = 0
    uv_exp = 0.0
    audit_open = deficiency = litigation = 0
    high_risk = 0
    hv_n = 0
    hv_cons = 0.0
    missing_n = 0
    insp = 0.0
    challan = defaced = bank = 0.0
    urban_regs = rural_regs = 0
    urban_rev = rural_rev = 0.0
    pop_by_dist: dict[str, int] = {}
    regs_by_dist: dict[str, int] = defaultdict(int)
    fy_rev: dict[str, float] = defaultdict(float)
    sro_rev: dict[str, float] = defaultdict(float)
    sro_tgt: dict[str, float] = defaultdict(float)
    sro_fy: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    sro_meta: dict[str, dict] = {}
    month_n: dict[str, int] = defaultdict(int)
    month_order = ["Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar"]
    reasons: dict[str, int] = defaultdict(int)
    ageing: dict[str, int] = defaultdict(int)
    wait_slot: dict[str, list] = defaultdict(lambda: [0.0, 0])
    officers: dict[str, int] = defaultdict(int)
    field_miss: dict[str, int] = defaultdict(int)
    urban_rural_n = {"Urban": 0, "Rural": 0}

    for d in docs:
        r = _rev(d)
        stamp += d.get("stamp_duty") or 0
        fee += d.get("reg_fee") or 0
        cess += d.get("cess") or 0
        target += d.get("target_share") or 0
        fy_rev[d.get("fy") or ""] += r
        sname = d.get("sro") or ""
        sro_rev[sname] += r
        sro_tgt[sname] += d.get("target_share") or 0
        sro_fy[sname][d.get("fy") or ""] += r
        sro_meta[sname] = {"district": d.get("district"), "division": d.get("division"), "sro": sname}
        cons += d.get("consideration") or 0
        ur = d.get("urban_rural") or "Rural"
        urban_rural_n[ur] = urban_rural_n.get(ur, 0) + 1
        if ur == "Urban":
            urban_regs += 1
            urban_rev += r
        else:
            rural_regs += 1
            rural_rev += r
        dist = d.get("district") or ""
        pop_by_dist[dist] = d.get("population_proxy") or 800_000
        if d.get("rejected"):
            rejected += 1
            reasons[d.get("reject_reason") or "Other"] += 1
        elif d.get("pending"):
            pending += 1
            ageing[d.get("age_bucket") or "0–7"] += 1
        else:
            completed += 1
            regs_by_dist[dist] += 1
            month_n[d.get("month") or ""] += 1
            if d.get("sla_ok"):
                sla_ok += 1
            hours_sum += d.get("completion_hours") or 0
            hours_n += 1
            if d.get("joint_ownership"):
                joint += 1
            if d.get("woman_owner"):
                woman += 1
            if d.get("mutated"):
                mutated += 1
            officers[d.get("officer") or ""] += 1
        wait_sum += d.get("wait_min") or 0
        wait_n += 1
        sl = d.get("slot") or SLOTS[0]
        wait_slot[sl][0] += d.get("wait_min") or 0
        wait_slot[sl][1] += 1
        if d.get("online"):
            online += 1
        if d.get("uv_flag"):
            uv_n += 1
            uv_exp += d.get("uv_exposure") or 0
        if d.get("audit_open"):
            audit_open += 1
        if d.get("deficiency"):
            deficiency += 1
        if d.get("litigation"):
            litigation += 1
        if d.get("high_value") or (d.get("consideration") or 0) >= HIGH_VALUE_INR:
            hv_n += 1
            hv_cons += d.get("consideration") or 0
        if d.get("uv_flag") and (d.get("high_value") or (d.get("consideration") or 0) >= HIGH_VALUE_INR):
            high_risk += 1
        if (d.get("missing_field_count") or 0) > 0:
            missing_n += 1
            for f in d.get("missing_fields") or []:
                field_miss[f] += 1
        insp += d.get("inspection_extra_cr") or 0
        challan += d.get("challan_amt") or 0
        defaced += d.get("defaced_amt") or 0
        bank += d.get("bank_received") or 0

    this_fy = fy or ("2025-26" if fy_rev.get("2025-26") else (next(iter(fy_rev), "2025-26")))
    prior_fy = "2024-25" if this_fy == "2025-26" else "2025-26"
    growth_rows = []
    for sname, byfy in sro_fy.items():
        prior = byfy.get(prior_fy) or 0
        cur = byfy.get(this_fy) or 0
        g = _pct(cur - prior, prior) if prior else 0.0
        meta = sro_meta.get(sname, {})
        growth_rows.append({**meta, "growth_pct": g, "rev_cr": _cr(cur), "prior_cr": _cr(prior)})
    growth_rows.sort(key=lambda x: x["growth_pct"], reverse=True)

    rev_rows = [{**sro_meta.get(s, {}), "revenue_cr": _cr(v)} for s, v in sro_rev.items()]
    rev_rows.sort(key=lambda x: x["revenue_cr"], reverse=True)
    ach_rows = []
    for s, v in sro_rev.items():
        ach_rows.append({**sro_meta.get(s, {}), "achievement": _pct(v, sro_tgt.get(s) or 0), "revenue_cr": _cr(v)})
    ach_rows.sort(key=lambda x: x["achievement"])

    seasonal = [{"month": m, "count": month_n.get(m, 0), "peak": False} for m in month_order]
    top3 = set(x["month"] for x in sorted(seasonal, key=lambda x: x["count"], reverse=True)[:3])
    for row in seasonal:
        row["peak"] = row["month"] in top3
    peak_count = max((x["count"] for x in seasonal), default=0)

    offered = sum(s.get("offered") or 0 for s in slots)
    used = sum(s.get("used") or 0 for s in slots)
    util_sros = [s.get("utilisation") or 0 for s in sros] if sros else []
    staff_util = round(sum(util_sros) / len(util_sros), 1) if util_sros else 0.0

    density_rows = []
    dens_vals = []
    for dist, n in regs_by_dist.items():
        pop = pop_by_dist.get(dist) or 800_000
        dens = round(n / pop * 1000, 4) if pop else 0
        dens_vals.append(dens)
        density_rows.append({"name": dist, "density": dens, "registrations": n})
    density_rows.sort(key=lambda x: x["density"], reverse=True)
    avg_density = round(sum(dens_vals) / len(dens_vals), 4) if dens_vals else 0.0

    officer_table = [{"officer": k, "completed": v} for k, v in sorted(officers.items(), key=lambda x: -x[1])[:20]]
    n_off = len([k for k in officers if k])
    per_off = round(completed / n_off, 1) if n_off else 0.0

    gap = _cr(challan - bank)
    values = {
        "REV-08": _pct(stamp + fee + cess, target),
        "REV-07": _cr(fy_rev.get(prior_fy) or fy_rev.get("2024-25") or 0),
        "SRO-REV": rev_rows[0]["revenue_cr"] if rev_rows else 0.0,
        "SRO-GROWTH": growth_rows[0]["growth_pct"] if growth_rows else 0.0,
        "SRO-LOW": ach_rows[0]["achievement"] if ach_rows else 0.0,
        "REG-11": completed,
        "SRV-11": round(hours_sum / hours_n, 1) if hours_n else 0.0,
        "PEN-01": pending,
        "SRV-03": _pct(sla_ok, completed),
        "REG-15": _pct(rejected, completed + rejected),
        "SRV-04": round(wait_sum / wait_n, 1) if wait_n else 0.0,
        "SRV-10": _pct(online, total),
        "SRV-06": _pct(used, offered) if offered else 0.0,
        "CAP-09": per_off,
        "CAP-02": staff_util,
        "REG-16": avg_density,
        "REG-03": round((cons / completed / 100_000), 2) if completed else 0.0,
        "REG-12": _pct(joint, completed),
        "REG-13": _pct(woman, completed),
        "RSK-14": litigation,
        "REG-14": _pct(mutated, completed),
        "RSK-01": uv_n,
        "RSK-02": _cr(uv_exp),
        "RSK-12": audit_open,
        "RSK-13": deficiency,
        "RSK-04": high_risk,
        "DQA-07": _pct(missing_n, total),
        "PEAK-01": peak_count,
        "REG-17": hv_n,
        "REG-18": _cr(hv_cons),
        "REG-05": _pct(urban_regs, urban_regs + rural_regs),
        "RSK-15": round(insp, 3),
        "PAY-01": _cr(challan),
        "PAY-02": _pct(defaced, challan),
        "PAY-04": _cr(bank),
        "PAY-05": gap,
    }
    related = {
        "stamp_duty_cr": _cr(stamp),
        "reg_fee_cr": _cr(fee),
        "cess_cr": _cr(cess),
        "target_cr": _cr(target),
        "revenue_by_fy": [{"fy": k, "revenue_cr": _cr(v)} for k, v in sorted(fy_rev.items())],
        "uv_count": uv_n,
        "uv_exposure_cr": _cr(uv_exp),
        "hv_count": hv_n,
        "hv_value_cr": _cr(hv_cons),
        "urban_regs": urban_regs,
        "rural_regs": rural_regs,
        "urban_rev_cr": _cr(urban_rev),
        "rural_rev_cr": _cr(rural_rev),
        "challan_cr": _cr(challan),
        "defaced_cr": _cr(defaced),
        "completion_hours": values["SRV-11"],
        "online_count": online,
        "joint_count": joint,
        "woman_count": woman,
        "mutated_count": mutated,
        "litigation": litigation,
        "audit_open": audit_open,
        "deficiency": deficiency,
        "high_risk": high_risk,
        "inspection_extra_cr": values["RSK-15"],
        "avg_consideration": values["REG-03"],
        "sla_ok": sla_ok,
    }
    breakdowns = {
        "sro_revenue_top10": rev_rows[:10],
        "sro_growth_top10": growth_rows[:10],
        "sro_achievement_low10": ach_rows[:10],
        "volume_series": [{"month": m, "count": month_n.get(m, 0)} for m in month_order],
        "seasonal": seasonal,
        "rejection_reasons": [{"reason": k, "count": v} for k, v in sorted(reasons.items(), key=lambda x: -x[1])],
        "ageing": [{"bucket": k, "count": v} for k, v in ageing.items()],
        "wait_by_slot": [{"slot": k, "avg_wait": round(v[0] / v[1], 1) if v[1] else 0} for k, v in wait_slot.items()],
        "officer_table": officer_table,
        "geo_density": density_rows,
        "missing_by_field": [{"field": k, "count": v, "pct": _pct(v, total)} for k, v in sorted(field_miss.items(), key=lambda x: -x[1])],
        "recon": {"challan": _cr(challan), "bank": _cr(bank), "defaced": _cr(defaced), "gap": gap},
        "duty_stack": [
            {"step": "Stamp duty", "value": _cr(stamp)},
            {"step": "Registration fees", "value": _cr(fee)},
            {"step": "Cess", "value": _cr(cess)},
        ],
        "urban_rural": [
            {"segment": "Urban", "registrations": urban_regs, "revenue_cr": _cr(urban_rev)},
            {"segment": "Rural", "registrations": rural_regs, "revenue_cr": _cr(rural_rev)},
        ],
        "sro_util": [{"name": s.get("name"), "district": s.get("district"), "code": s.get("code"),
                      "utilisation": s.get("utilisation"), "division": s.get("division")} for s in sros[:40]],
    }
    return values, related, breakdowns


@mis_router.get("/executive/mis")
async def executive_mis(
    fy: str | None = None,
    year: str | None = None,
    quarter: str | None = None,
    month: str | None = None,
    date: str | None = None,
    division: str | None = None,
    district: str | None = None,
    sro: str | None = None,
    urbanRural: str | None = None,
    block: str | None = None,
    municipality: str | None = None,
    documentType: str | None = None,
    propertyType: str | None = None,
    landType: str | None = None,
    serviceType: str | None = None,
    officer: str | None = None,
    gender: str | None = None,
    ageGroup: str | None = None,
    slot: str | None = None,
    ageBucket: str | None = None,
    reason: str | None = None,
    valueRange: str | None = None,
    defaceStatus: str | None = None,
    inspectionTeam: str | None = None,
    auditYear: str | None = None,
    dataField: str | None = None,
    workspace: int | None = Query(default=None),
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    require_perm(user, "executive", "read")
    scope = effective_scope(user, perspective)
    match = query_match(
        scope, fy=fy, year=year, quarter=quarter, month=month, date=date,
        division=division, district=district, sro=sro, urban_rural=urbanRural,
        block=block, municipality=municipality, document_type=documentType,
        property_type=propertyType, land_type=landType, service_type=serviceType,
        officer=officer, gender=gender, age_group=ageGroup, slot=slot,
        age_bucket=ageBucket, reason=reason, value_range=valueRange,
        deface_status=defaceStatus, inspection_team=inspectionTeam,
        audit_year=auditYear, data_field=dataField,
    )
    docs = await db.registration_facts.find(match, {"_id": 0}).to_list(12000)
    slot_match = {k: match[k] for k in ("division", "district", "sro", "date", "slot") if k in match}
    slots = await db.appointment_slots.find(slot_match, {"_id": 0}).to_list(8000)
    sro_q: dict[str, Any] = {}
    if "division" in match:
        sro_q["division"] = match["division"]
    if "district" in match:
        sro_q["district"] = match["district"]
    if "sro" in match:
        sro_q["name"] = match["sro"]
    sros = await db.sros.find(sro_q, {"_id": 0}).to_list(500)

    values, related, breakdowns = _aggregate(docs, slots, sros, fy)
    allow = WORKSPACE_IDS.get(int(workspace)) if workspace else None
    sections_map: dict[str, dict] = {}
    for spec in KPI_ITEMS:
        if allow and spec["id"] not in allow:
            continue
        sid = spec["section"]
        if sid not in sections_map:
            sections_map[sid] = {"id": sid, "title": spec["title"], "items": []}
        val = values.get(spec["id"], 0)
        if val is None:
            val = 0
        rel = {k: related[k] for k in spec["related"] if k in related}
        item = {
            "id": spec["id"],
            "objective": spec["objective"],
            "kpi": spec["kpi"],
            "value": val,
            "unit": spec["unit"],
            "related": rel,
            "workspace_id": spec["workspace_id"],
            "filters": spec["filters"],
        }
        item.update(collision_tile_meta(spec["id"]))
        sections_map[sid]["items"].append(item)
    filters_applied = {k: v for k, v in match.items()}
    mapping = {it["id"]: it["id"] for sec in sections_map.values() for it in sec["items"] if it["id"] in (
        "REV-08", "REV-07", "REG-11", "REG-12", "REG-13", "REG-14", "REG-15", "REG-16",
        "REG-17", "REG-18", "SRV-03", "SRV-04", "SRV-06", "SRV-10", "SRV-11", "PEN-01",
        "CAP-02", "CAP-09", "RSK-01", "RSK-02", "RSK-04", "RSK-12", "RSK-13", "RSK-14",
        "RSK-15", "PAY-01", "PAY-02", "PAY-04", "PAY-05", "REG-03", "REG-05", "DQA-07",
    )}
    payload = {
        "filters_applied": filters_applied,
        "dimensions_used": filters_applied,
        "sections": list(sections_map.values()),
        "breakdowns": breakdowns,
        "related": related,
        "sandbox": True,
        "note": "Certified-sandbox registration facts — not live i-SARITA/GRAS.",
    }
    return stamp_kpis(payload, mapping)


@mis_router.get("/executive/mis/dimensions")
async def mis_dimensions(
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    require_perm(user, "executive", "read")
    scope = effective_scope(user, perspective)
    match = rbac_match(scope)
    pipeline = [
        {"$match": match},
        {"$group": {
            "_id": None,
            "districts": {"$addToSet": "$district"},
            "sros": {"$addToSet": "$sro"},
            "fys": {"$addToSet": "$fy"},
            "months": {"$addToSet": "$month"},
            "quarters": {"$addToSet": "$quarter"},
            "property_types": {"$addToSet": "$property_type"},
            "document_types": {"$addToSet": "$document_type"},
            "service_types": {"$addToSet": "$service_type"},
            "land_types": {"$addToSet": "$land_type"},
            "officers": {"$addToSet": "$officer"},
            "genders": {"$addToSet": "$gender"},
            "age_groups": {"$addToSet": "$age_group"},
            "slots": {"$addToSet": "$slot"},
            "age_buckets": {"$addToSet": "$age_bucket"},
            "reasons": {"$addToSet": "$reject_reason"},
            "blocks": {"$addToSet": "$block"},
            "municipalities": {"$addToSet": "$municipality"},
            "value_ranges": {"$addToSet": "$value_range"},
            "deface_statuses": {"$addToSet": "$deface_status"},
            "inspection_teams": {"$addToSet": "$inspection_team"},
            "audit_years": {"$addToSet": "$audit_year"},
            "urban_rural": {"$addToSet": "$urban_rural"},
        }},
    ]
    rows = await db.registration_facts.aggregate(pipeline).to_list(1)
    dim = rows[0] if rows else {}
    dim.pop("_id", None)
    for k, v in list(dim.items()):
        dim[k] = sorted([x for x in (v or []) if x is not None], key=lambda x: str(x))
    dim["data_fields"] = ["party_name", "property_address", "consideration", "survey_no", "aadhaar"]
    offices = filter_sros(await db.sros.find({}, {"_id": 0, "code": 1, "name": 1, "district": 1}).to_list(500), scope)
    dim["sro_options"] = sro_option_rows(offices)
    return {"scope": {"role": scope.get("role"), "district": scope.get("district")}, "dimensions": dim}
