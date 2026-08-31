"""Service / Pendency / Capacity helpers.

Numbers come from certify snapshot ratios, SRO mart, appointment_slots,
registration_facts (MIS `_aggregate`), and refund_cases. Simulation reuses
`/api/office/simulate` (staff + 0.05 per counter). Attribution is descriptive.
"""
from __future__ import annotations

from datetime import datetime

from analytics import _pct

ADDITIVE_IDS = {
    "PEN-01", "PEN-02", "PEN-03", "PEN-05", "PEN-06", "PEN-07", "PEN-08", "PEN-09",
    "SRV-01", "CAP-04",
}

# Certify snapshot constants vs office/MIS marts — documented, not "fixed".
RECONCILE_NOTES = [
    "Command Centre PEN-01 is sum(districts.pendency); Office backlog is sum(sros.backlog).",
    "Certify SRV-04 is a statewide constant (34 min); Office avg_wait_min is mean(sros.wait_p50). Metric pages overlay the SRO mean when the office mart is present.",
    "Certify CAP-02 is 78.0; Office capacity_utilisation is demand/capacity on SROs. Metric pages overlay the Office formula when SROs exist.",
    "Office completion_rate is a %; catalog SRV-01 is completed-service count (semantic_gap).",
    "CAP-07 catalog is office score 0–100; Office total_sros is an office count alias with semantic_gap.",
    "CAP-06 catalog is peak/avg index; Office overloaded_offices is a count of utilisation>100 (semantic_gap).",
    "PEN-02/03/05/06 are catalog ratios of PEN-01 (0.45 / 0.18 / 0.08 / 0.03) — not a second queue ledger.",
    "Simulation uses the existing office_simulate formula; extended hours map to the counter factor (0.05). Human review required.",
]

AGE_BUCKETS = ("0–7", "8–30", "31–90", "90+")


def normalize_age_bucket(label: str | None) -> str:
    raw = label or ""
    if raw in ("31+", "31–90"):
        return "31–90"
    return raw


def case_in_age_bucket(case: dict, wanted: str | None) -> bool:
    if not wanted:
        return True
    want = normalize_age_bucket(wanted)
    raw = case.get("age_bucket") or case.get("ageBucket")
    if raw:
        return normalize_age_bucket(raw) == want
    try:
        age = int(case.get("age_days") or case.get("age") or 0)
    except (TypeError, ValueError):
        age = 0
    if want == "0–7":
        return age <= 7
    if want == "8–30":
        return 8 <= age <= 30
    if want == "31–90":
        return 31 <= age <= 90
    if want == "90+":
        return age > 90
    return True
REFUND_STAGES = ("Intake", "Scrutiny", "Clarification", "Approval", "Payment")
MONTH_ORDER = ("Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar")
OPS_FACTS_IDS = ("SRV-06", "SRV-11", "CAP-09", "REG-15")


def _mean(rows: list, key: str):
    vals = [r.get(key) for r in (rows or []) if r.get(key) is not None]
    if not vals:
        return None
    try:
        return round(sum(float(v) for v in vals) / len(vals), 1)
    except (TypeError, ValueError):
        return None


def scale_ops_snap(snap: dict, *, pend_share: float, scoped_districts: list, scoped_sros: list) -> dict:
    """Recompute additive PEN/SRV counts from scoped districts; overlay Office SRO formulas.

    Does not replace PEN-01 with sum(sros.backlog) — that grain belongs to the Office dashboard.
    """
    out = dict(snap or {})
    districts = scoped_districts or []
    if not districts:
        overlay = sro_overlay(scoped_sros)
        out.update(overlay)
        return out
    pend = sum(d.get("pendency") or 0 for d in districts)
    out["PEN-01"] = float(pend)
    out["PEN-02"] = float(int(pend * 0.45))
    out["PEN-03"] = float(int(pend * 0.18))
    out["PEN-05"] = float(int(pend * 0.08))
    out["PEN-06"] = float(max(1, int(pend * 0.03))) if pend else 0.0
    sla_vals = [d.get("sla_compliance") for d in districts if d.get("sla_compliance") is not None]
    if sla_vals:
        sla = round(sum(sla_vals) / len(sla_vals), 1)
        out["SRV-03"] = sla
        out["PEN-10"] = round(100 - sla, 1)
    online = _mean(districts, "online_share")
    if online is not None:
        out["SRV-08"] = online
        out["SRV-10"] = online
    out["SRV-01"] = float(sum(d.get("registrations") or 0 for d in districts))
    share = pend_share if pend_share is not None else 1.0
    if abs(share - 1.0) >= 1e-9:
        for mid in ("PEN-07", "PEN-08", "PEN-09"):
            if out.get(mid) is not None:
                try:
                    out[mid] = round(float(out[mid]) * share, 2)
                except (TypeError, ValueError):
                    continue
    overlay = sro_overlay(scoped_sros)
    out.update(overlay)
    return out


def sro_overlay(sros: list) -> dict:
    """Office-dashboard formulas from the SRO mart. Empty if no offices."""
    rows = sros or []
    if not rows:
        return {}
    demand = sum(s.get("demand") or 0 for s in rows)
    cap = sum(s.get("capacity") or 0 for s in rows)
    out = {
        "SRV-02": _mean(rows, "first_time_right"),
        "SRV-04": _mean(rows, "wait_p50"),
        "SRV-05": _mean(rows, "wait_p90"),
        "SRV-07": _mean(rows, "no_show_rate"),
        "CAP-02": _pct(demand, cap),
        "CAP-07": _mean(rows, "score"),
        "CAP-04": float(len(rows) * 40),
    }
    return {k: v for k, v in out.items() if v is not None}


def facts_ops_from_aggregate(values: dict) -> dict:
    """MIS `_aggregate` IDs that belong to SRV/CAP. Never overlay PEN-01 or SRO wait/util."""
    out = {}
    for mid in OPS_FACTS_IDS:
        if values.get(mid) is not None:
            out[mid] = values[mid]
    return out


def _p90(vals: list):
    nums = [float(v) for v in vals if v is not None]
    if not nums:
        return None
    nums.sort()
    idx = min(int(round(0.9 * (len(nums) - 1))), len(nums) - 1)
    return round(nums[idx], 1)


def sro_metric_value(s: dict, metric_id: str):
    row = s or {}
    if metric_id == "SRV-04":
        return row.get("wait_p50")
    if metric_id == "SRV-05":
        return row.get("wait_p90")
    if metric_id == "SRV-02":
        return row.get("first_time_right")
    if metric_id == "SRV-07":
        return row.get("no_show_rate")
    if metric_id.startswith("PEN"):
        return row.get("backlog")
    if metric_id in ("CAP-02", "CAP-06", "SRV-06"):
        return row.get("utilisation")
    if metric_id == "CAP-07":
        return row.get("score")
    if metric_id == "CAP-04":
        return row.get("demand")
    if metric_id == "CAP-03":
        return 1 if (row.get("utilisation") or 0) > 100 else 0
    if metric_id in ("SRV-01", "CAP-01"):
        return row.get("demand")
    if metric_id == "CAP-05":
        return row.get("backlog")
    if metric_id in ("SRV-03", "SRV-10", "SRV-08"):
        return row.get("first_time_right")
    return row.get("utilisation")


def division_ops_rows(districts: list, metric_id: str, sros: list | None = None) -> list[dict]:
    groups: dict[str, list] = {}
    for d in districts or []:
        groups.setdefault(d.get("division") or "—", []).append(d)
    rows = []
    for name, ds in groups.items():
        names = {x.get("name") for x in ds}
        dist_sros = [
            s for s in (sros or [])
            if s.get("division") == name or s.get("district") in names
        ]
        fake = {
            "name": name,
            "division": name,
            "pendency": sum(x.get("pendency") or 0 for x in ds),
            "registrations": sum(x.get("registrations") or 0 for x in ds),
            "sla_compliance": _mean(ds, "sla_compliance"),
            "online_share": _mean(ds, "online_share"),
            "avg_wait_min": _mean(ds, "avg_wait_min"),
        }
        rows.append({
            "name": name,
            "division": name,
            "value": ops_geo_value(fake, metric_id, dist_sros),
            "pendency": fake["pendency"],
            "registrations": fake["registrations"],
            "sla_compliance": fake["sla_compliance"],
        })
    return sorted(rows, key=lambda r: -(r.get("value") or 0))


def group_counts(docs: list, field: str, *, pending_only: bool = False) -> list[dict]:
    counts: dict[str, int] = {}
    for d in docs or []:
        if pending_only and not d.get("pending"):
            continue
        key = d.get(field) or "—"
        counts[key] = counts.get(key, 0) + 1
    return [{"name": k, "value": v, "attribution": "descriptive"} for k, v in sorted(counts.items(), key=lambda x: -x[1])]


def _avg(vals: list):
    nums = [float(v) for v in vals if v is not None]
    if not nums:
        return None
    return round(sum(nums) / len(nums), 1)


def monthly_ops_series(docs: list, metric_id: str) -> list[dict]:
    waits: dict[str, list] = {m: [] for m in MONTH_ORDER}
    hours: dict[str, list] = {m: [] for m in MONTH_ORDER}
    pending: dict[str, int] = {m: 0 for m in MONTH_ORDER}
    completed: dict[str, int] = {m: 0 for m in MONTH_ORDER}
    sla_ok: dict[str, int] = {m: 0 for m in MONTH_ORDER}
    for d in docs or []:
        m = d.get("month")
        if m not in pending:
            continue
        if d.get("pending"):
            pending[m] += 1
            continue
        if d.get("rejected"):
            continue
        completed[m] += 1
        if d.get("sla_ok"):
            sla_ok[m] += 1
        if d.get("wait_min") is not None:
            waits[m].append(d.get("wait_min"))
        if d.get("completion_hours") is not None:
            hours[m].append(d.get("completion_hours"))
    series = []
    running = 0.0
    for m in MONTH_ORDER:
        if not pending[m] and not completed[m]:
            continue
        if metric_id == "SRV-04":
            val = _avg(waits[m])
        elif metric_id == "SRV-05":
            val = _p90(waits[m])
        elif metric_id == "SRV-11":
            val = _avg(hours[m])
        elif metric_id == "SRV-03":
            val = _pct(sla_ok[m], completed[m]) if completed[m] else None
        elif metric_id.startswith("PEN"):
            val = pending[m]
        else:
            val = completed[m]
        point = {"period": m, "value": val if val is not None else 0, "attribution": "descriptive"}
        if metric_id in ("SRV-04", "SRV-05") or waits[m]:
            point["p50"] = _avg(waits[m])
            point["p90"] = _p90(waits[m])
        if metric_id.startswith("PEN"):
            running += float(point["value"] or 0)
            point["cumulative"] = running
            point["inflow"] = pending[m]
            point["outflow"] = completed[m]
        series.append(point)
    return series


def concentration(districts: list) -> dict:
    rows = sorted(districts or [], key=lambda d: -(d.get("pendency") or 0))
    total = sum(d.get("pendency") or 0 for d in rows) or 1
    top3 = sum(d.get("pendency") or 0 for d in rows[:3])
    top = rows[0] if rows else {}
    return {
        "top_district": top.get("name"),
        "top_value": top.get("pendency"),
        "top3_share": _pct(top3, total),
        "attribution": "descriptive",
    }


def mask_case(row: dict, role: str | None) -> dict:
    out = {
        "id": row.get("case_no") or row.get("id"),
        "title": row.get("title") or row.get("case_no") or row.get("id"),
        "district": row.get("district"),
        "sro": row.get("sro"),
        "stage": row.get("stage") or row.get("status"),
        "age_days": row.get("age_days") or row.get("age"),
        "sla_status": row.get("sla_status"),
        "status": row.get("status") or row.get("sla_status"),
        "officer": row.get("officer") or row.get("assignee") or row.get("owner"),
        "type": "case",
        "attribution": "descriptive",
    }
    if role and role != "IGR-HQ":
        out["officer"] = "masked"
    return {k: v for k, v in out.items() if v is not None}


def ageing_from_snap(snap: dict) -> list[dict]:
    """Catalog age split of PEN-01. 90+ only when PEN-08 (refund) is in the snap as itself."""
    s = snap or {}
    total = float(s.get("PEN-01") or 0)
    gt7 = float(s.get("PEN-02") or 0)
    gt30 = float(s.get("PEN-03") or 0)
    buckets = [
        {"bucket": "0–7", "count": max(total - gt7, 0), "attribution": "descriptive"},
        {"bucket": "8–30", "count": max(gt7 - gt30, 0), "attribution": "descriptive"},
        {"bucket": "31–90", "count": max(gt30, 0), "attribution": "descriptive"},
    ]
    if s.get("PEN-08") is not None:
        buckets.append({"bucket": "90+", "count": float(s.get("PEN-08") or 0), "attribution": "descriptive", "related": "PEN-08"})
    return buckets


def ageing_from_facts(docs: list) -> list[dict]:
    counts = {b: 0 for b in AGE_BUCKETS}
    for d in docs or []:
        if not d.get("pending"):
            continue
        b = d.get("age_bucket")
        if b in counts:
            counts[b] += 1
    if not any(counts.values()):
        return []
    return [{"bucket": k, "count": v, "attribution": "descriptive"} for k, v in counts.items()]


def service_funnel(snap: dict, slots: list | None = None) -> list[dict]:
    offered = used = None
    if slots:
        offered = sum(s.get("offered") or 0 for s in slots)
        used = sum(s.get("used") or 0 for s in slots)
    s = snap or {}
    completed = s.get("SRV-01")
    ftr_pct = s.get("SRV-02")
    ftr = None
    if completed is not None and ftr_pct is not None:
        try:
            ftr = round(float(completed) * float(ftr_pct) / 100.0, 0)
        except (TypeError, ValueError):
            ftr = None
    rows = [
        {"stage": "Slots offered", "id": "SRV-06", "count": offered},
        {"stage": "Slots used", "id": "SRV-06", "count": used},
        {"stage": "Services completed", "id": "SRV-01", "count": completed},
        {"stage": "First-time-right (descriptive)", "id": "SRV-02", "count": ftr},
    ]
    return [r for r in rows if r["count"] is not None]


def refund_stage_funnel(cases: list) -> list[dict]:
    """PEN-07 funnel stages are refund_cases.stage names only (Intake…Payment)."""
    rows = []
    for st in REFUND_STAGES:
        rows.append({
            "stage": st, "id": "PEN-07",
            "count": len([c for c in (cases or []) if c.get("stage") == st]),
            "attribution": "descriptive",
            "source_field": "refund_cases.stage",
        })
    return rows


def stage_duration_waterfall(snap: dict) -> list[dict]:
    """Observed wait / completion components — not a timed process model."""
    s = snap or {}
    rows = [
        {"step": "Median wait (min)", "id": "SRV-04", "value": s.get("SRV-04"), "kind": "add"},
        {"step": "P90 wait (min)", "id": "SRV-05", "value": s.get("SRV-05"), "kind": "add"},
        {"step": "Avg completion (hours)", "id": "SRV-11", "value": s.get("SRV-11"), "kind": "add"},
        {"step": "SLA compliance %", "id": "SRV-03", "value": s.get("SRV-03"), "kind": "total"},
    ]
    return [r for r in rows if r["value"] is not None]


def wait_boxplot(sros: list) -> list[dict]:
    """P50–P90 range per office from the SRO mart (not fabricated quartiles)."""
    rows = []
    for s in sros or []:
        p50 = s.get("wait_p50")
        p90 = s.get("wait_p90")
        if p50 is None and p90 is None:
            continue
        rows.append({
            "name": s.get("name") or s.get("code"),
            "code": s.get("code"),
            "district": s.get("district"),
            "low": p50,
            "high": p90,
            "p50": p50,
            "p90": p90,
            "p95": s.get("wait_p95"),
            "utilisation": s.get("utilisation"),
            "attribution": "descriptive",
        })
    return sorted(rows, key=lambda r: -(r.get("p90") or 0))[:24]


def wait_histogram(sros: list, facts: list | None = None) -> list[dict]:
    vals = []
    if facts:
        vals = [d.get("wait_min") for d in facts if d.get("wait_min") is not None]
    if not vals:
        vals = [s.get("wait_p50") for s in (sros or []) if s.get("wait_p50") is not None]
    vals = [float(v) for v in vals if v is not None]
    if not vals:
        return []
    edges = [0, 15, 30, 45, 60, 90, 10_000]
    labels = ["0–15", "15–30", "30–45", "45–60", "60–90", "90+"]
    hist = [0] * len(labels)
    for v in vals:
        for i, hi in enumerate(edges[1:]):
            if v < hi:
                hist[i] += 1
                break
    return [
        {"bucket": labels[i], "count": hist[i], "attribution": "descriptive"}
        for i in range(len(labels)) if hist[i] > 0
    ]


def slot_heatmap(slots: list) -> list[dict]:
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    acc: dict[tuple[str, str], list] = {}
    for s in slots or []:
        slot = s.get("slot") or "—"
        day = "—"
        raw = s.get("date") or ""
        try:
            day = days[datetime.strptime(raw[:10], "%Y-%m-%d").weekday()]
        except (TypeError, ValueError):
            day = "—"
        key = (day, slot)
        acc.setdefault(key, [0, 0])
        acc[key][0] += s.get("used") or 0
        acc[key][1] += s.get("offered") or 0
    rows = []
    for (day, slot), (used, offered) in acc.items():
        rows.append({
            "district": day,
            "article": slot,
            "day": day,
            "slot": slot,
            "value": _pct(used, offered),
            "used": used,
            "offered": offered,
            "attribution": "descriptive",
        })
    return rows


def counter_heatmap(sros: list) -> list[dict]:
    rows = []
    for s in sros or []:
        rows.append({
            "district": s.get("district"),
            "code": s.get("code"),
            "sro": s.get("code"),
            "article": s.get("code") or s.get("name"),
            "value": s.get("utilisation"),
            "attribution": "descriptive",
        })
    return rows


def age_heatmap(districts: list, snap: dict) -> list[dict]:
    rows = []
    total = sum(d.get("pendency") or 0 for d in (districts or [])) or 1
    gt7 = (snap or {}).get("PEN-02") or 0
    gt30 = (snap or {}).get("PEN-03") or 0
    share7 = float(gt7) / total if total else 0.45
    share30 = float(gt30) / total if total else 0.18
    for d in districts or []:
        p = d.get("pendency") or 0
        rows.append({"district": d.get("name"), "ageBucket": "0–7", "article": "0–7", "value": round(max(p - p * share7, 0), 0), "attribution": "descriptive"})
        rows.append({"district": d.get("name"), "ageBucket": "8–30", "article": "8–30", "value": round(max(p * share7 - p * share30, 0), 0), "attribution": "descriptive"})
        rows.append({"district": d.get("name"), "ageBucket": "31–90", "article": "31+", "value": round(p * share30, 0), "attribution": "descriptive"})
    return rows


def rejection_pareto(facts: list) -> list[dict]:
    counts: dict[str, int] = {}
    for d in facts or []:
        if not d.get("rejected"):
            continue
        reason = d.get("reject_reason") or "Other"
        counts[reason] = counts.get(reason, 0) + 1
    return [
        {"driver": k, "impact": v, "attribution": "descriptive"}
        for k, v in sorted(counts.items(), key=lambda x: -x[1])
    ]


def demand_capacity(sros: list) -> list[dict]:
    rows = []
    for s in sros or []:
        rows.append({
            "name": s.get("name") or s.get("code"),
            "code": s.get("code"),
            "district": s.get("district"),
            "demand": s.get("demand"),
            "capacity": s.get("capacity"),
            "utilisation": s.get("utilisation"),
            "staff": s.get("staff"),
            "backlog": s.get("backlog"),
            "gap": round((s.get("demand") or 0) - (s.get("capacity") or 0), 0),
            "attribution": "descriptive",
        })
    return sorted(rows, key=lambda r: -(r.get("utilisation") or 0))


def workload_rows(sros: list, officer_table: list | None = None) -> list[dict]:
    if officer_table:
        return [{"driver": r.get("officer"), "impact": r.get("completed"), "attribution": "descriptive"} for r in officer_table]
    return [
        {"driver": s.get("name") or s.get("code"), "impact": s.get("demand"), "staff": s.get("staff"), "attribution": "descriptive"}
        for s in (sros or [])[:20]
    ]


def burn_down(snap: dict) -> list[dict]:
    """Descriptive linear clear of PEN-01 over CAP-05 days."""
    backlog = (snap or {}).get("PEN-01")
    days = (snap or {}).get("CAP-05") or 14
    try:
        start = float(backlog or 0)
        n = max(int(days), 1)
    except (TypeError, ValueError):
        return []
    return [
        {"period": f"D{i}", "value": round(max(start * (1 - i / n), 0), 1), "attribution": "descriptive"}
        for i in range(n + 1)
    ]


def inflow_outflow(facts: list) -> list[dict]:
    month_in: dict[str, int] = {}
    month_out: dict[str, int] = {}
    for d in facts or []:
        m = d.get("month") or ""
        if d.get("pending"):
            month_in[m] = month_in.get(m, 0) + 1
        elif not d.get("rejected"):
            month_out[m] = month_out.get(m, 0) + 1
    if not month_in and not month_out:
        return []
    rows = []
    for m in MONTH_ORDER:
        inf = month_in.get(m, 0)
        outf = month_out.get(m, 0)
        if not inf and not outf:
            continue
        rows.append({
            "period": m, "inflow": inf, "outflow": outf,
            "clearance_ratio": _pct(outf, inf) if inf else None,
            "attribution": "descriptive",
        })
    return rows


def simulate_office(sro: dict, *, added_staff: int = 0, added_counters: int = 0, extended_hours: int = 0) -> dict:
    """Same formula as analytics.office_simulate. extended_hours ≡ extra counters (0.05)."""
    s = sro or {}
    staff = s.get("staff") or 0
    extra_counters = int(added_counters or 0) + int(extended_hours or 0)
    new_staff = staff + int(added_staff or 0)
    factor = staff / max(new_staff, 1) if staff else 1
    wait_p50 = s.get("wait_p50") or 0
    wait_p90 = s.get("wait_p90") or 0
    util = s.get("utilisation") or 0
    new_wait_p50 = round(wait_p50 * factor * (1 - 0.05 * extra_counters), 0)
    new_wait_p90 = round(wait_p90 * factor * (1 - 0.05 * extra_counters), 0)
    new_util = round(util * factor, 1)
    return {
        "kind": "simulation",
        "formula": "office_simulate: wait *= (staff/new_staff) * (1 - 0.05 * counters_or_hours)",
        "sro": s.get("code"),
        "name": s.get("name"),
        "before": {"staff": staff, "wait_p50": wait_p50, "wait_p90": wait_p90, "utilisation": util},
        "after": {
            "staff": new_staff,
            "wait_p50": max(3, new_wait_p50),
            "wait_p90": max(6, new_wait_p90),
            "utilisation": new_util,
        },
        "wait_reduction_pct": _pct(wait_p50 - max(3, new_wait_p50), wait_p50),
        "note": "Simulation — not observed data. Human review required before staffing or hours changes.",
        "extended_hours_mapped_to_counters": int(extended_hours or 0),
    }


def redistribute_descriptive(sros: list) -> dict:
    """Equal-share demand vs capacity. Descriptive only."""
    rows = sros or []
    n = len(rows) or 1
    total_d = sum(s.get("demand") or 0 for s in rows)
    equal = total_d / n
    return {
        "kind": "simulation",
        "attribution": "descriptive",
        "equal_share_demand": round(equal, 1),
        "offices": [
            {
                "code": s.get("code"),
                "observed_demand": s.get("demand"),
                "equal_share": round(equal, 1),
                "capacity": s.get("capacity"),
            }
            for s in rows[:12]
        ],
        "note": "Appointment redistribution is an equal-share sketch — not a scheduling model.",
    }


def breach_queue(cases: list, *, metric_id: str) -> list[dict]:
    """Preventive SLA view. Probability is a coarse band from age, not a model score."""
    out = []
    for c in cases or []:
        age = c.get("age_days") or c.get("age") or 0
        sla = c.get("sla_status") or ("Breached" if age > 90 else ("At Risk" if age > 60 else "On Track"))
        left = c.get("sla_days_left")
        if left is None:
            left = max(90 - int(age), 0) if sla != "Breached" else 0
        if sla == "On Track" and metric_id != "PEN-05":
            continue
        if metric_id == "PEN-05" and sla == "On Track":
            continue
        band = "high" if sla == "Breached" or (isinstance(left, (int, float)) and left <= 0) else (
            "medium" if sla == "At Risk" or (isinstance(left, (int, float)) and left <= 14) else "low"
        )
        reason = c.get("stage") or c.get("primary_reason") or c.get("type") or "Queue delay"
        action = "Expedite scrutiny" if reason in ("Scrutiny", "Clarification") else "Assign reviewer"
        if sla == "Breached":
            action = "Escalate — already outside SLA"
        out.append({
            "id": c.get("case_no") or c.get("id"),
            "title": c.get("title") or c.get("case_no") or c.get("id"),
            "district": c.get("district"),
            "sro": c.get("sro") or c.get("assignee"),
            "stage": c.get("stage") or c.get("status"),
            "age_days": age,
            "remaining_sla": left,
            "predicted_breach_band": band,
            "bottleneck": reason,
            "owner": c.get("officer") or c.get("assignee") or c.get("owner"),
            "recommended_action": action,
            "status": sla,
            "severity": "High" if band == "high" else "Medium",
            "metric": metric_id,
            "human_review_required": True,
            "attribution": "descriptive",
        })
    out.sort(key=lambda r: (0 if r["predicted_breach_band"] == "high" else 1, r.get("remaining_sla") or 0))
    return out


def case_timeline(case: dict) -> list[dict]:
    created = (case or {}).get("created")
    stage = (case or {}).get("stage") or (case or {}).get("status")
    cycles = (case or {}).get("clarification_cycles")
    rows = [
        {"at": created, "event": "Opened", "attribution": "descriptive"},
        {"at": None, "event": f"Current: {stage}", "attribution": "descriptive"},
    ]
    if cycles:
        rows.append({"at": None, "event": f"Clarification loops: {cycles}", "attribution": "descriptive"})
    return rows


def refund_amount_waterfall(cases: list) -> list[dict]:
    """Pending ₹ Lakh by stage — same grain as Refund.js pending_amount_cr."""
    pending = [c for c in (cases or []) if c.get("status") == "Pending"]
    rows = []
    for st in REFUND_STAGES:
        amt = round(sum(c.get("amount_lakh") or 0 for c in pending if c.get("stage") == st), 1)
        rows.append({"step": st, "value": amt, "kind": "add", "attribution": "descriptive"})
    total = round(sum(c.get("amount_lakh") or 0 for c in pending), 1)
    if rows:
        rows.append({"step": "Pending amount ₹L", "value": total, "kind": "total", "attribution": "descriptive"})
    return rows


def clarification_loop_rows(cases: list) -> list[dict]:
    rows = []
    for c in cases or []:
        n = c.get("clarification_cycles") or 0
        if n <= 0:
            continue
        rows.append({
            "id": c.get("case_no") or c.get("id"),
            "district": c.get("district"),
            "stage": c.get("stage"),
            "loops": n,
            "amount_lakh": c.get("amount_lakh"),
            "attribution": "descriptive",
        })
    return sorted(rows, key=lambda r: -(r.get("loops") or 0))


def officer_concentration(cases: list) -> list[dict]:
    """Officer workload share — seed has no beneficiary field."""
    counts: dict[str, dict] = {}
    for c in cases or []:
        own = c.get("officer") or "—"
        bucket = counts.setdefault(own, {"driver": own, "impact": 0, "amount_lakh": 0})
        bucket["impact"] += 1
        bucket["amount_lakh"] = round(bucket["amount_lakh"] + (c.get("amount_lakh") or 0), 1)
    return sorted(counts.values(), key=lambda r: -r["impact"])


def refund_status_rows(cases: list) -> list[dict]:
    counts: dict[str, int] = {}
    for c in cases or []:
        st = c.get("status") or "—"
        counts[st] = counts.get(st, 0) + 1
    return [{"driver": k, "impact": v, "attribution": "descriptive"} for k, v in sorted(counts.items(), key=lambda x: -x[1])]


def ops_geo_value(d: dict, metric_id: str, sros: list | None = None):
    if metric_id in ("SRV-04", "SRV-05"):
        if sros:
            dist = [s for s in sros if s.get("district") == d.get("name")]
            key = "wait_p50" if metric_id == "SRV-04" else "wait_p90"
            return _mean(dist or sros, key)
        return d.get("avg_wait_min")
    if metric_id in ("SRV-03",):
        return d.get("sla_compliance")
    if metric_id in ("SRV-10", "SRV-08"):
        return d.get("online_share")
    if metric_id.startswith("PEN"):
        return d.get("pendency")
    if metric_id.startswith("CAP") and sros:
        dist = [s for s in sros if s.get("district") == d.get("name")]
        if metric_id == "CAP-02":
            demand = sum(s.get("demand") or 0 for s in dist)
            cap = sum(s.get("capacity") or 0 for s in dist)
            return _pct(demand, cap)
        if metric_id == "CAP-07":
            return _mean(dist, "score")
        if metric_id == "CAP-03":
            return len([s for s in dist if (s.get("utilisation") or 0) > 100])
    if metric_id == "SRV-01":
        return d.get("registrations")
    return d.get("pendency") if metric_id.startswith("PEN") else d.get("avg_wait_min")
