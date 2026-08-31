"""Citizen Journey KPI calculation utilities — deterministic, testable."""
from __future__ import annotations

from statistics import median

from cj_journey_mart import build_improvement_backlog


def safe_rate(numerator: float, denominator: float, *, scale: float = 100.0) -> float | None:
    if denominator is None or denominator <= 0:
        return None
    return round((numerator / denominator) * scale, 2)


def safe_pct(numerator: float, denominator: float) -> float | None:
    return safe_rate(numerator, denominator, scale=100.0)


def per_thousand(numerator: float, denominator: float) -> float | None:
    return safe_rate(numerator, denominator, scale=1000.0)


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    xs = sorted(values)
    if len(xs) == 1:
        return round(xs[0], 2)
    k = (len(xs) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(xs) - 1)
    if f == c:
        return round(xs[f], 2)
    return round(xs[f] + (xs[c] - xs[f]) * (k - f), 2)


def _pctile_from_list(values: list[float], p: float) -> float | None:
    return percentile(values, p)


def delta(current: float | None, previous: float | None) -> dict:
    if current is None or previous is None:
        return {"absolute": None, "percentage": None}
    abs_d = round(current - previous, 2)
    pct_d = round((abs_d / previous) * 100, 2) if previous else None
    return {"absolute": abs_d, "percentage": pct_d}


def status_for(value: float | None, *, direction: str, target: float | None,
               warning: float | None, critical: float | None) -> str:
    if value is None or target is None:
        return "unknown"
    if direction == "lower_is_better":
        if critical is not None and value >= critical:
            return "critical"
        if warning is not None and value >= warning:
            return "warning"
        if value <= target:
            return "on_track"
        return "at_risk"
    if direction == "higher_is_better":
        if critical is not None and value <= critical:
            return "critical"
        if warning is not None and value <= warning:
            return "warning"
        if value >= target:
            return "on_track"
        return "at_risk"
    return "context"


def funnel_completion(funnel: list[dict]) -> dict:
    if not funnel or len(funnel) < 2:
        return {"starts": None, "completions": None, "completion_rate": None, "abandonment_rate": None}
    start = float(funnel[0].get("count") or 0)
    end = float(funnel[-1].get("count") or 0)
    comp = safe_pct(end, start)
    aband = round(100 - comp, 2) if comp is not None else None
    return {
        "starts": int(start) if start else None,
        "completions": int(end) if end else None,
        "completion_rate": comp,
        "abandonment_rate": aband,
    }


def stage_conversions(funnel: list[dict]) -> list[dict]:
    rows = []
    for i, row in enumerate(funnel):
        cur = float(row.get("count") or 0)
        nxt = float(funnel[i + 1].get("count") or 0) if i + 1 < len(funnel) else None
        conv = safe_pct(nxt, cur) if nxt is not None else None
        drop = round(100 - conv, 2) if conv is not None else None
        rows.append({
            "stage": row.get("stage"),
            "entrants": int(cur),
            "completions": int(nxt) if nxt is not None else None,
            "conversion_rate": conv,
            "drop_off_rate": drop,
        })
    return rows


def csat_top_box(csat_trend: list[dict], *, scale_max: float = 5.0) -> float | None:
    """Proxy: mean CSAT as % of scale until response-level mart exists."""
    vals = [float(r["csat"]) for r in csat_trend if r.get("csat") is not None]
    if not vals:
        return None
    mean = sum(vals) / len(vals)
    return round((mean / scale_max) * 100, 2)


def effort_survey_score(csat_trend: list[dict]) -> float | None:
    vals = [float(r["effort"]) for r in csat_trend if r.get("effort") is not None]
    if not vals:
        return None
    return round(sum(vals) / len(vals), 2)


def friction_composite(frictions: list[dict]) -> float | None:
    """Descriptive mean of friction heatmap cells (0–100 scale proxy)."""
    vals = [float(f.get("value") or 0) for f in frictions if f.get("value") is not None]
    if not vals:
        return None
    return round(sum(vals) / len(vals), 1)


def evaluate_from_journey(kpi_id: str, journey: dict | None) -> dict:
    """Best-effort value from statewide citizen_journey fixture. Others return pending."""
    j = journey or {}
    funnel = j.get("funnel") or []
    stats = funnel_completion(funnel)
    csat_trend = j.get("csat_trend") or []
    frictions = j.get("frictions") or []
    call_drivers = j.get("call_drivers") or []

    pending = {"value": None, "previous": None, "integration_status": "pending_mart", "source": "registry"}

    if kpi_id == "CJ-KPI-001":
        return {"value": stats["starts"], "integration_status": "seed_mart", "source": "citizen_journey.funnel"}
    if kpi_id == "CJ-KPI-002":
        return {"value": stats["completion_rate"], "integration_status": "seed_mart", "source": "citizen_journey.funnel"}
    if kpi_id == "CJ-KPI-003":
        return {"value": stats["abandonment_rate"], "integration_status": "seed_mart", "source": "citizen_journey.funnel"}
    if kpi_id == "CJ-KPI-004":
        stages = stage_conversions(funnel)
        avg = None
        rates = [s["conversion_rate"] for s in stages if s.get("conversion_rate") is not None]
        if rates:
            avg = round(sum(rates) / len(rates), 2)
        return {"value": avg, "integration_status": "seed_mart", "source": "citizen_journey.funnel", "stages": stages}
    if kpi_id == "CJ-KPI-005":
        stages = stage_conversions(funnel)
        avg = None
        rates = [s["drop_off_rate"] for s in stages if s.get("drop_off_rate") is not None]
        if rates:
            avg = round(sum(rates) / len(rates), 2)
        return {"value": avg, "integration_status": "seed_mart", "source": "citizen_journey.funnel"}
    if kpi_id == "CJ-KPI-047":
        v = csat_top_box(csat_trend)
        return {"value": v, "integration_status": "seed_mart", "source": "citizen_journey.csat_trend"}
    if kpi_id == "CJ-KPI-048":
        v = effort_survey_score(csat_trend)
        return {"value": v, "integration_status": "seed_mart", "source": "citizen_journey.csat_trend"}
    if kpi_id == "CJ-KPI-040" and call_drivers:
        avoid = [float(r.get("avoidable") or 0) for r in call_drivers]
        return {"value": round(sum(avoid) / len(avoid), 1), "integration_status": "seed_mart", "source": "citizen_journey.call_drivers"}
    if kpi_id == "CJ-KPI-055":
        v = friction_composite(frictions)
        return {"value": v, "integration_status": "seed_mart", "source": "citizen_journey.frictions"}

    return pending


def evaluate_from_mart(kpi_id: str, rollup: dict | None) -> dict:
    """Evaluate CJ-KPI from event-mart rollups (Phase 2)."""
    r = rollup or {}
    pending = {"value": None, "previous": None, "integration_status": "pending_mart", "source": "cj_journey_events"}

    if not r.get("journey_count"):
        return pending

    def ok(val, source="cj_journey_mart"):
        return {"value": val, "integration_status": "event_mart", "source": source}

    starts = r.get("starts") or 0
    completed = r.get("completed") or 0
    abandoned = r.get("abandoned") or 0

    if kpi_id == "CJ-KPI-001":
        return ok(starts)
    if kpi_id == "CJ-KPI-002":
        return ok(safe_pct(completed, starts))
    if kpi_id == "CJ-KPI-003":
        return ok(safe_pct(abandoned, starts))
    if kpi_id == "CJ-KPI-004":
        funnel = r.get("funnel_12") or []
        rates = []
        for i in range(len(funnel) - 1):
            cur = funnel[i].get("count") or 0
            nxt = funnel[i + 1].get("count") or 0
            conv = safe_pct(nxt, cur)
            if conv is not None:
                rates.append(conv)
        avg = round(sum(rates) / len(rates), 2) if rates else None
        return {**ok(avg), "stages": funnel}
    if kpi_id == "CJ-KPI-005":
        ev = evaluate_from_mart("CJ-KPI-004", r)
        if ev.get("value") is None:
            return ev
        return ok(round(100 - ev["value"], 2))
    if kpi_id == "CJ-KPI-006":
        return ok(safe_pct(r.get("first_time_completed") or 0, completed))
    if kpi_id == "CJ-KPI-007":
        durs = r.get("durations_hours") or []
        med = percentile([d * 24 for d in durs], 50) if durs else None
        return {**ok(med), "unit": "hours", "p75": percentile([d * 24 for d in durs], 75), "p90": percentile([d * 24 for d in durs], 90)}
    if kpi_id == "CJ-KPI-008":
        return ok(safe_pct(r.get("digital_completed") or 0, r.get("digital_starts") or 0))
    if kpi_id == "CJ-KPI-009":
        errs = r.get("form_errors") or 0
        score = max(0, min(100, round(100 - (errs / max(starts, 1)) * 10 - (r.get("multi_attempt") or 0) / max(starts, 1) * 15, 1)))
        return ok(score)
    if kpi_id == "CJ-KPI-010":
        return ok(safe_pct(r.get("repeat_visits") or 0, r.get("office_journeys") or 0))
    if kpi_id == "CJ-KPI-011":
        return ok(safe_pct(r.get("support_repeat") or 0, r.get("support_started") or 0))
    if kpi_id == "CJ-KPI-012":
        return ok(safe_pct(r.get("multi_attempt") or 0, starts))
    if kpi_id == "CJ-KPI-013":
        return ok(safe_pct(r.get("form_corrected") or 0, r.get("form_done") or 0))
    if kpi_id == "CJ-KPI-014":
        return ok(safe_pct(r.get("form_resubmitted") or 0, r.get("form_done") or 0))
    if kpi_id == "CJ-KPI-015":
        return ok(safe_pct(r.get("search_success") or 0, r.get("search_total") or 0))
    if kpi_id == "CJ-KPI-016":
        z = max(0, (r.get("search_total") or 0) - (r.get("search_success") or 0))
        return ok(safe_pct(z, r.get("search_total") or 0))
    if kpi_id == "CJ-KPI-017":
        return ok(safe_pct(max(0, (r.get("search_total") or 0) - (r.get("search_success") or 0)), r.get("search_total") or 0))
    if kpi_id == "CJ-KPI-018":
        return ok(safe_pct(r.get("form_done") or 0, r.get("form_starts") or 0))
    if kpi_id == "CJ-KPI-019":
        return ok(safe_pct(r.get("form_errors") or 0, max((r.get("form_starts") or 0) * 20, 1)))
    if kpi_id == "CJ-KPI-020":
        return ok(safe_pct(r.get("form_saved") or 0, r.get("form_starts") or 0))
    if kpi_id == "CJ-KPI-021":
        return ok(safe_pct(r.get("auth_ok") or 0, r.get("auth_attempts") or 0))
    if kpi_id == "CJ-KPI-022":
        return ok(safe_pct(r.get("otp_fail") or 0, r.get("auth_attempts") or 0))
    if kpi_id == "CJ-KPI-023":
        return ok(safe_pct(r.get("pay_ok") or 0, r.get("pay_started") or 0))
    if kpi_id == "CJ-KPI-024":
        return ok(safe_pct(r.get("pay_fail") or 0, r.get("pay_started") or 0))
    if kpi_id == "CJ-KPI-025":
        retries = max(0, (r.get("pay_started") or 0) - (r.get("pay_ok") or 0))
        return ok(safe_pct(retries, r.get("pay_started") or 0))
    if kpi_id == "CJ-KPI-026":
        recon = r.get("reconciliation_hours") or []
        return {**ok(_pctile_from_list(recon, 50)), "unit": "hours", "p75": _pctile_from_list(recon, 75), "p90": _pctile_from_list(recon, 90)}
    if kpi_id == "CJ-KPI-027":
        return ok(safe_pct(r.get("pay_fail_abandon") or 0, r.get("pay_fail") or 0))
    if kpi_id == "CJ-KPI-028":
        return ok(safe_pct(r.get("appt_booked") or 0, r.get("appt_search") or 0))
    if kpi_id == "CJ-KPI-029":
        lead = r.get("appt_lead_days") or []
        return {**ok(_pctile_from_list(lead, 50)), "unit": "days", "p75": _pctile_from_list(lead, 75), "p90": _pctile_from_list(lead, 90)}
    if kpi_id == "CJ-KPI-030":
        return ok(safe_pct(r.get("appt_booked") or 0, r.get("appt_search") or 0))
    if kpi_id == "CJ-KPI-031":
        return ok(safe_pct(r.get("appt_resched") or 0, r.get("appt_booked") or 0))
    if kpi_id == "CJ-KPI-032":
        return ok(safe_pct(r.get("appt_cancel") or 0, r.get("appt_booked") or 0))
    if kpi_id == "CJ-KPI-033":
        return ok(safe_pct(r.get("appt_noshow") or 0, r.get("appt_booked") or 0))
    if kpi_id == "CJ-KPI-034":
        wait = r.get("office_wait_minutes") or []
        return {**ok(_pctile_from_list(wait, 50)), "unit": "min", "p75": _pctile_from_list(wait, 75), "p90": _pctile_from_list(wait, 90)}
    if kpi_id == "CJ-KPI-035":
        svc = r.get("office_service_minutes") or []
        return {**ok(_pctile_from_list(svc, 50)), "unit": "min", "p75": _pctile_from_list(svc, 75), "p90": _pctile_from_list(svc, 90)}
    if kpi_id == "CJ-KPI-036":
        return ok(safe_pct(r.get("office_ftr") or 0, r.get("office_journeys") or 0))
    if kpi_id == "CJ-KPI-037":
        return ok(per_thousand(r.get("support_started") or 0, starts))
    if kpi_id == "CJ-KPI-038":
        return ok(safe_pct(r.get("support_resolved") or 0, r.get("support_started") or 0))
    if kpi_id == "CJ-KPI-039":
        handle = r.get("support_handle_minutes") or []
        return {**ok(_pctile_from_list(handle, 50)), "unit": "min", "p75": _pctile_from_list(handle, 75), "p90": _pctile_from_list(handle, 90)}
    if kpi_id == "CJ-KPI-040":
        return ok(safe_pct(r.get("support_avoidable") or 0, r.get("support_classified") or 0))
    if kpi_id == "CJ-KPI-041":
        return ok(safe_pct(r.get("support_resolved") or 0, r.get("support_started") or 0))
    if kpi_id == "CJ-KPI-042":
        return ok(per_thousand(r.get("griev_created") or 0, completed))
    if kpi_id == "CJ-KPI-044":
        return ok(safe_pct(max(0, (r.get("griev_created") or 0) - (r.get("griev_resolved") or 0)), r.get("griev_resolved") or 0))
    if kpi_id == "CJ-KPI-043":
        res_h = r.get("grievance_resolution_hours") or []
        return {**ok(_pctile_from_list([h / 24 for h in res_h], 50)), "unit": "days", "p75": _pctile_from_list([h / 24 for h in res_h], 75), "p90": _pctile_from_list([h / 24 for h in res_h], 90)}
    if kpi_id == "CJ-KPI-045":
        sev = r.get("grievance_severity") or []
        return ok(round(sum(sev) / len(sev), 1) if sev else None)
    if kpi_id == "CJ-KPI-046":
        baseline = max((r.get("completed") or 0) * 0.04, 1)
        spike = ((r.get("griev_created") or 0) - baseline) / baseline * 100
        return ok(round(max(0, spike), 1))
    if kpi_id == "CJ-KPI-047":
        scores = r.get("csat_scores") or []
        if not scores:
            return pending
        top = sum(1 for s in scores if s >= 4)
        return ok(safe_pct(top, len(scores)))
    if kpi_id == "CJ-KPI-048":
        scores = r.get("effort_scores") or []
        if not scores:
            return pending
        return ok(round(sum(scores) / len(scores), 2))
    if kpi_id == "CJ-KPI-049":
        langs = r.get("lang_counts") or {}
        total_lang = sum(langs.values()) or 0
        if not total_lang:
            return pending
        top = max(langs.values())
        return ok(safe_pct(top, total_lang))
    if kpi_id == "CJ-KPI-050":
        return ok(safe_pct(r.get("language_switches") or 0, r.get("multilingual_sessions") or 0))
    if kpi_id == "CJ-KPI-051":
        return ok(safe_pct(r.get("tech_errors") or 0, r.get("tech_requests") or 0))
    if kpi_id == "CJ-KPI-052":
        return ok(safe_pct(r.get("tech_error_abandon") or 0, r.get("journeys_with_tech_error") or 0))
    if kpi_id == "CJ-KPI-053":
        affected = r.get("journeys_with_tech_error") or 0
        active = r.get("starts") or 0
        return ok(round((1 - affected / max(active, 1)) * 100, 2))
    if kpi_id == "CJ-KPI-054":
        lat = r.get("latency_ms") or []
        return {**ok(_pctile_from_list(lat, 50)), "unit": "ms", "p75": _pctile_from_list(lat, 75), "p90": _pctile_from_list(lat, 90)}
    if kpi_id == "CJ-KPI-055":
        parts = [
            evaluate_from_mart("CJ-KPI-003", r).get("value"),
            evaluate_from_mart("CJ-KPI-051", r).get("value"),
            safe_pct(r.get("support_repeat") or 0, r.get("support_started") or 0),
            safe_pct(r.get("form_errors") or 0, max((r.get("form_starts") or 0), 1)),
        ]
        nums = [p for p in parts if p is not None]
        return ok(round(min(100, sum(nums) / len(nums)), 1) if nums else None)
    if kpi_id == "CJ-KPI-056":
        backlog = build_improvement_backlog(r)
        return ok(backlog[0]["opportunity_score"] if backlog else None)
    if kpi_id == "CJ-KPI-057":
        parts = [
            evaluate_from_mart("CJ-KPI-002", r).get("value"),
            evaluate_from_mart("CJ-KPI-006", r).get("value"),
            evaluate_from_mart("CJ-KPI-047", r).get("value"),
        ]
        nums = [p for p in parts if p is not None]
        return ok(round(sum(nums) / len(nums), 1) if nums else None)
    if kpi_id == "CJ-KPI-058":
        return ok((r.get("dq") or {}).get("event_coverage_pct"))
    if kpi_id == "CJ-KPI-059":
        return ok((r.get("dq") or {}).get("journey_linking_pct"))
    if kpi_id == "CJ-KPI-060":
        return ok((r.get("dq") or {}).get("missing_event_pct"))
    if kpi_id == "CJ-KPI-061":
        return ok((r.get("dq") or {}).get("duplicate_event_pct"))
    if kpi_id == "CJ-KPI-062":
        return ok((r.get("dq") or {}).get("classification_confidence"))

    # Fall back to legacy statewide doc for any remaining
    return pending


def evaluate_kpi(kpi_id: str, *, journey: dict | None = None, rollup: dict | None = None) -> dict:
    """Prefer event mart rollups; fall back to citizen_journey fixture."""
    if rollup and rollup.get("journey_count"):
        ev = evaluate_from_mart(kpi_id, rollup)
        if ev.get("integration_status") == "event_mart":
            return ev
    return evaluate_from_journey(kpi_id, journey)
