"""Citizen Journey KPI service layer."""
from __future__ import annotations

from datetime import datetime, timezone

from cj_journey_mart import (
    EVENT_CATALOGUE,
    JOURNEY_STAGES,
    build_appointment_experience,
    build_data_quality_experience,
    build_digital_experience,
    build_governance_experience,
    build_grievance_experience,
    build_improvement_experience,
    build_incidents_experience,
    build_language_experience,
    build_mining_experience,
    build_payment_experience,
    build_satisfaction_experience,
    build_support_experience,
    compute_cohort_summary,
    compute_district_rollups,
    compute_friction_matrix,
    compute_rollups,
    compute_stage_drill,
    data_quality_report,
    get_journey_path,
    get_stage_drill_detail,
    sample_journey_paths,
    stage_from_slug,
    stage_slug,
)
from cj_metric_calc import delta, evaluate_kpi, stage_conversions, status_for
from cj_metric_registry import (
    CJ_DEFAULT_FILTERS,
    CJ_DRILL_HIERARCHY,
    CJ_METRIC_VERSION,
    CJ_MODULES,
    get_cj_metric,
    is_cj_known,
    list_cj_metrics,
)
from cj_module_registry import get_cj_module, is_cj_module, list_cj_modules
from cj_query import enforce_cj_scope
from db import db
from metric_errors import MetricError
from rbac import effective_scope, require_perm


class CitizenJourneyMetricService:
    def _scoped_params(self, user, params: dict | None, perspective: str | None) -> tuple[dict, dict]:
        scope = effective_scope(user, perspective)
        scoped = enforce_cj_scope(scope, params or {})
        return scoped, scope

    async def _context(self, params: dict) -> tuple[dict, dict]:
        rollup = await compute_rollups(params)
        journey = await db.citizen_journey.find_one({"id": "statewide"}, {"_id": 0}) or {}
        return rollup, journey

    async def list_kpis(self, user, *, module: str | None = None, family: str | None = None, q: str | None = None):
        require_perm(user, "citizen", "read")
        return {
            "version": CJ_METRIC_VERSION,
            "count": len(list_cj_metrics()),
            "items": list_cj_metrics(module=module, family=family, q=q),
        }

    async def get_kpi(self, user, kpi_id: str):
        require_perm(user, "citizen", "read")
        if not is_cj_known(kpi_id):
            raise MetricError("unknown_metric", f"Unknown CJ-KPI: {kpi_id}", status_code=404)
        rec = get_cj_metric(kpi_id)
        rec["filters"] = CJ_DEFAULT_FILTERS
        rec["drill_route"] = f"/citizen-journey/kpi/{kpi_id}"
        return rec

    async def filter_schema(self, user):
        require_perm(user, "citizen", "read")
        return {
            "filters": CJ_DEFAULT_FILTERS,
            "drill_hierarchy": CJ_DRILL_HIERARCHY,
            "modules": CJ_MODULES,
        }

    async def summary(self, user, kpi_id: str, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        if not is_cj_known(kpi_id):
            raise MetricError("unknown_metric", f"Unknown CJ-KPI: {kpi_id}", status_code=404)
        rec = get_cj_metric(kpi_id)
        scoped, scope = self._scoped_params(user, params, perspective)
        rollup, journey = await self._context(scoped)
        eval_row = evaluate_kpi(kpi_id, journey=journey, rollup=rollup)
        value = eval_row.get("value")
        prev = eval_row.get("previous")
        d = delta(value, prev)
        st = status_for(
            value,
            direction=rec["direction"],
            target=rec.get("target"),
            warning=rec.get("warning_threshold"),
            critical=rec.get("critical_threshold"),
        )
        integration = eval_row.get("integration_status", "pending_mart")
        coverage = "event_mart" if integration == "event_mart" else ("statewide_fixture" if integration == "seed_mart" else "pending")
        return {
            "id": kpi_id,
            "name": rec["name"],
            "unit": rec["unit"],
            "formula": rec["formula"],
            "value": value,
            "previous": prev,
            "delta": d,
            "target": rec.get("target"),
            "target_variance": round(value - rec["target"], 2) if value is not None and rec.get("target") is not None else None,
            "status": st,
            "direction": rec["direction"],
            "integration_status": integration,
            "data_source": eval_row.get("source"),
            "freshness": {
                "as_of": datetime.now(timezone.utc).isoformat(),
                "label": rec.get("refresh_frequency", "Daily"),
                "coverage": coverage,
            },
            "data_quality": {
                "status": "ok" if integration in ("event_mart", "seed_mart") else "pending",
                "dependency": rec.get("data_quality_dependency"),
                "mart": rollup.get("dq"),
            },
            "scope": scope,
            "filters_applied": {k: scoped.get(k) for k in CJ_DEFAULT_FILTERS if scoped.get(k)},
            "catalog_analog": rec.get("catalog_analog"),
            "extra": {k: v for k, v in eval_row.items() if k not in ("value", "previous", "integration_status", "source")},
        }

    async def series(self, user, kpi_id: str, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        if not is_cj_known(kpi_id):
            raise MetricError("unknown_metric", f"Unknown CJ-KPI: {kpi_id}", status_code=404)
        rec = get_cj_metric(kpi_id)
        scoped, _scope = self._scoped_params(user, params, perspective)
        rollup, journey = await self._context(scoped)
        eval_row = evaluate_kpi(kpi_id, journey=journey, rollup=rollup)
        integration = eval_row.get("integration_status", "pending_mart")
        points = []
        if kpi_id in ("CJ-KPI-047", "CJ-KPI-048", "CJ-KPI-009"):
            if integration == "event_mart" and rollup.get("csat_scores"):
                key = "csat" if kpi_id == "CJ-KPI-047" else "effort"
                scores = rollup.get("csat_scores") if key == "csat" else rollup.get("effort_scores") or []
                if scores:
                    points.append({"period": "current", "value": eval_row.get("value"), "target": rec.get("target")})
            else:
                key = "csat" if kpi_id == "CJ-KPI-047" else "effort"
                for row in journey.get("csat_trend") or []:
                    points.append({"period": row.get("month"), "value": row.get(key), "target": rec.get("target")})
        elif kpi_id in ("CJ-KPI-002", "CJ-KPI-003"):
            points.append({"period": "current", "value": eval_row.get("value"), "target": rec.get("target")})
        return {
            "id": kpi_id,
            "unit": rec["unit"],
            "points": points,
            "integration_status": integration if points else "pending_mart",
        }

    async def breakdown(self, user, kpi_id: str, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        if not is_cj_known(kpi_id):
            raise MetricError("unknown_metric", f"Unknown CJ-KPI: {kpi_id}", status_code=404)
        scoped, _scope = self._scoped_params(user, params, perspective)
        dim = scoped.get("dimension") or "journeyStage"
        rollup, journey = await self._context(scoped)
        eval_row = evaluate_kpi(kpi_id, journey=journey, rollup=rollup)
        rows = []
        if kpi_id in ("CJ-KPI-004", "CJ-KPI-005") and dim == "journeyStage":
            if eval_row.get("integration_status") == "event_mart" and rollup.get("funnel_12"):
                for s in stage_conversions(rollup["funnel_12"]):
                    rows.append({
                        "label": s.get("stage"),
                        "value": s.get("conversion_rate") if kpi_id == "CJ-KPI-004" else s.get("drop_off_rate"),
                        "entrants": s.get("entrants"),
                    })
            else:
                for s in eval_row.get("stages") or []:
                    rows.append({
                        "label": s.get("stage"),
                        "value": s.get("conversion_rate") if kpi_id == "CJ-KPI-004" else s.get("drop_off_rate"),
                        "entrants": s.get("entrants"),
                    })
        elif kpi_id == "CJ-KPI-049" and dim == "language":
            if rollup.get("lang_counts"):
                total = sum(rollup["lang_counts"].values()) or 1
                for lang, n in sorted(rollup["lang_counts"].items(), key=lambda x: -x[1]):
                    rows.append({"label": lang, "value": round(n / total * 100, 1)})
            else:
                for lang in journey.get("languages") or []:
                    rows.append({"label": lang.get("lang"), "value": lang.get("share")})
        elif kpi_id == "CJ-KPI-040" and dim == "issueCategory":
            for d in journey.get("call_drivers") or []:
                rows.append({"label": d.get("driver"), "value": d.get("avoidable"), "calls": d.get("calls")})
        return {
            "id": kpi_id,
            "dimension": dim,
            "rows": rows,
            "integration_status": eval_row.get("integration_status", "pending_mart") if rows else "pending_mart",
        }

    async def stages(self, user):
        require_perm(user, "citizen", "read")
        return {"stages": JOURNEY_STAGES, "count": len(JOURNEY_STAGES)}

    async def journey_path(self, user, journey_id: str):
        require_perm(user, "citizen", "read")
        path = await get_journey_path(journey_id)
        if not path:
            raise MetricError("not_found", f"Journey not found: {journey_id}", status_code=404)
        return path

    async def dq_report(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        return await data_quality_report(scoped)

    async def event_catalogue(self, user):
        require_perm(user, "citizen", "read")
        return {"events": EVENT_CATALOGUE, "count": len(EVENT_CATALOGUE)}

    async def list_modules(self, user):
        require_perm(user, "citizen", "read")
        return {"count": len(CJ_MODULES), "items": list_cj_modules()}

    async def _kpi_summaries(self, kpi_ids: list[str], params: dict, rollup: dict, journey: dict) -> list[dict]:
        rows = []
        for kid in kpi_ids:
            if not is_cj_known(kid):
                continue
            rec = get_cj_metric(kid)
            ev = evaluate_kpi(kid, journey=journey, rollup=rollup)
            value = ev.get("value")
            rows.append({
                "id": kid,
                "name": rec["name"],
                "unit": rec["unit"],
                "value": value,
                "target": rec.get("target"),
                "status": status_for(
                    value,
                    direction=rec["direction"],
                    target=rec.get("target"),
                    warning=rec.get("warning_threshold"),
                    critical=rec.get("critical_threshold"),
                ),
                "integration_status": ev.get("integration_status", "pending_mart"),
                "family": rec["family"],
                "drill_route": f"/citizen-journey/kpi/{kid}",
            })
        return rows

    async def module_dashboard(self, user, module_id: str, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        if not is_cj_module(module_id):
            raise MetricError("unknown_module", f"Unknown CJ module: {module_id}", status_code=404)
        mod = get_cj_module(module_id)
        scoped, scope = self._scoped_params(user, params, perspective)
        rollup, journey = await self._context(scoped)
        featured = mod["featured_kpis"] or [k["id"] for k in mod["kpis"][:8]]
        kpi_rows = await self._kpi_summaries(featured, scoped, rollup, journey)

        panels: dict = {}
        panel_ids = mod["panels"]
        integration = "event_mart" if rollup.get("journey_count") else "pending_mart"

        if "funnel" in panel_ids:
            funnel = rollup.get("funnel_12") or journey.get("funnel_12") or journey.get("funnel") or []
            panels["funnel"] = funnel
        if "stage_conversions" in panel_ids and rollup.get("funnel_12"):
            panels["stage_conversions"] = stage_conversions(rollup["funnel_12"])
        if "sankey" in panel_ids and panels.get("funnel"):
            funnel = panels["funnel"]
            links = []
            for i in range(len(funnel) - 1):
                links.append({
                    "source": funnel[i]["stage"],
                    "target": funnel[i + 1]["stage"],
                    "value": funnel[i + 1].get("count") or 0,
                })
            panels["sankey"] = {"nodes": [f["stage"] for f in funnel], "links": links}
        if "district_map" in panel_ids:
            panels["district_map"] = await compute_district_rollups(scoped)
        if "friction_heatmap" in panel_ids:
            mart_cells = await compute_friction_matrix(scoped)
            if mart_cells:
                panels["friction_heatmap"] = mart_cells
            else:
                panels["friction_heatmap"] = [
                    {**f, "row": f.get("stage"), "col": f.get("issue")}
                    for f in (journey.get("frictions") or [])
                ]
        if "language_share" in panel_ids:
            if rollup.get("lang_counts"):
                total = sum(rollup["lang_counts"].values()) or 1
                panels["language_share"] = [
                    {"lang": lang, "share": round(n / total * 100, 1)}
                    for lang, n in sorted(rollup["lang_counts"].items(), key=lambda x: -x[1])
                ]
            else:
                panels["language_share"] = journey.get("languages") or []
        if "csat_trend" in panel_ids:
            panels["csat_trend"] = journey.get("csat_trend") or []
        if "call_drivers" in panel_ids:
            panels["call_drivers"] = journey.get("call_drivers") or []
        if "cohorts" in panel_ids:
            panels["cohorts"] = await compute_cohort_summary(scoped) if rollup.get("journey_count") else (journey.get("cohorts") or [])
        if "sample_paths" in panel_ids and rollup.get("journey_count"):
            panels["sample_paths"] = await sample_journey_paths(limit=5)
        if "dq_summary" in panel_ids:
            panels["dq_summary"] = rollup.get("dq") or {}
        if "payment_breakdown" in panel_ids:
            panels["payment_breakdown"] = [
                {"label": "Success", "value": rollup.get("pay_ok") or 0},
                {"label": "Failed", "value": rollup.get("pay_fail") or 0},
                {"label": "Started", "value": rollup.get("pay_started") or 0},
            ]
        if "appointment_breakdown" in panel_ids:
            panels["appointment_breakdown"] = [
                {"label": "Booked", "value": rollup.get("appt_booked") or 0},
                {"label": "Rescheduled", "value": rollup.get("appt_resched") or 0},
                {"label": "Cancelled", "value": rollup.get("appt_cancel") or 0},
                {"label": "No-show", "value": rollup.get("appt_noshow") or 0},
            ]
        if "search_breakdown" in panel_ids:
            panels["search_breakdown"] = [
                {"label": "Search submitted", "value": rollup.get("search_total") or 0},
                {"label": "Result clicked", "value": rollup.get("search_success") or 0},
            ]
        if "forms_breakdown" in panel_ids:
            panels["forms_breakdown"] = [
                {"label": "Form starts", "value": rollup.get("form_starts") or 0},
                {"label": "Submitted", "value": rollup.get("form_done") or 0},
                {"label": "Field errors", "value": rollup.get("form_errors") or 0},
                {"label": "Saved", "value": rollup.get("form_saved") or 0},
            ]
        if "error_breakdown" in panel_ids:
            panels["error_breakdown"] = [
                {"label": "Technical errors", "value": rollup.get("tech_errors") or 0},
                {"label": "Abandoned journeys", "value": rollup.get("abandoned") or 0},
            ]
        if "alerts" in panel_ids:
            panels["alerts"] = [
                {"severity": "warning", "message": "Payment failure rate above target in 3 districts", "module": "M5"},
                {"severity": "info", "message": "CSAT trend improving month-on-month", "module": "M9"},
            ]
        if "experiments" in panel_ids:
            panels["experiments"] = journey.get("experiments") or []
        if "grievance_trend" in panel_ids:
            panels["grievance_trend"] = [
                {"label": "Created", "value": rollup.get("griev_created") or 0},
                {"label": "Resolved", "value": rollup.get("griev_resolved") or 0},
            ]
        if "registry" in panel_ids:
            panels["registry"] = {"kpi_count": mod["kpi_count"], "route": "/citizen-journey/registry"}

        mart_kpis = sum(1 for k in kpi_rows if k.get("integration_status") == "event_mart")
        return {
            "module_id": module_id,
            "name": mod["name"],
            "description": mod["description"],
            "route": mod["route"],
            "panels": panel_ids,
            "panel_data": panels,
            "kpis": kpi_rows,
            "kpi_count": mod["kpi_count"],
            "scope": scope,
            "filters_applied": {k: scoped.get(k) for k in CJ_DEFAULT_FILTERS if scoped.get(k)},
            "integration_status": integration,
            "mart_kpis": mart_kpis,
            "pending_kpis": len(kpi_rows) - mart_kpis,
        }

    async def stage_drill_all(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        rows = await compute_stage_drill(scoped)
        return {
            "stages": JOURNEY_STAGES,
            "count": len(rows),
            "rows": rows,
            "integration_status": "event_mart" if rows else "pending_mart",
        }

    async def stage_drill_one(self, user, stage_slug_param: str, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        stage = stage_from_slug(stage_slug_param)
        if not stage:
            raise MetricError("not_found", f"Unknown journey stage: {stage_slug_param}", status_code=404)
        detail = await get_stage_drill_detail(stage, scoped)
        if not detail:
            raise MetricError("not_found", f"No drill data for stage: {stage}", status_code=404)
        rollup, journey = await self._context(scoped)
        kpi_summaries = await self._kpi_summaries(detail.get("related_kpis") or [], scoped, rollup, journey)
        return {**detail, "kpi_summaries": kpi_summaries}

    async def experience_digital(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        exp = await build_digital_experience(scoped)
        rollup, journey = await self._context(scoped)
        exp["kpi_summaries"] = await self._kpi_summaries(exp.get("kpis") or [], scoped, rollup, journey)
        return exp

    async def experience_payment(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        exp = await build_payment_experience(scoped)
        rollup, journey = await self._context(scoped)
        exp["kpi_summaries"] = await self._kpi_summaries(exp.get("kpis") or [], scoped, rollup, journey)
        return exp

    async def experience_appointment(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        exp = await build_appointment_experience(scoped)
        rollup, journey = await self._context(scoped)
        exp["kpi_summaries"] = await self._kpi_summaries(exp.get("kpis") or [], scoped, rollup, journey)
        return exp

    async def experience_support(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        exp = await build_support_experience(scoped)
        rollup, journey = await self._context(scoped)
        exp["kpi_summaries"] = await self._kpi_summaries(exp.get("kpis") or [], scoped, rollup, journey)
        return exp

    async def experience_grievance(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        exp = await build_grievance_experience(scoped)
        rollup, journey = await self._context(scoped)
        exp["kpi_summaries"] = await self._kpi_summaries(exp.get("kpis") or [], scoped, rollup, journey)
        return exp

    async def experience_satisfaction(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        exp = await build_satisfaction_experience(scoped)
        rollup, journey = await self._context(scoped)
        exp["kpi_summaries"] = await self._kpi_summaries(exp.get("kpis") or [], scoped, rollup, journey)
        return exp

    async def experience_language(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        exp = await build_language_experience(scoped)
        rollup, journey = await self._context(scoped)
        exp["kpi_summaries"] = await self._kpi_summaries(exp.get("kpis") or [], scoped, rollup, journey)
        return exp

    async def experience_mining(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        exp = await build_mining_experience(scoped)
        rollup, journey = await self._context(scoped)
        exp["kpi_summaries"] = await self._kpi_summaries(exp.get("kpis") or [], scoped, rollup, journey)
        return exp

    async def experience_incidents(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        exp = await build_incidents_experience(scoped)
        rollup, journey = await self._context(scoped)
        exp["kpi_summaries"] = await self._kpi_summaries(exp.get("kpis") or [], scoped, rollup, journey)
        return exp

    async def experience_improvement(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        exp = await build_improvement_experience(scoped)
        rollup, journey = await self._context(scoped)
        exp["kpi_summaries"] = await self._kpi_summaries(exp.get("kpis") or [], scoped, rollup, journey)
        return exp

    async def experience_data_quality(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        exp = await build_data_quality_experience(scoped)
        rollup, journey = await self._context(scoped)
        exp["kpi_summaries"] = await self._kpi_summaries(exp.get("kpis") or [], scoped, rollup, journey)
        return exp

    async def experience_governance(self, user, params: dict, perspective: str | None = None):
        require_perm(user, "citizen", "read")
        scoped, _scope = self._scoped_params(user, params, perspective)
        return await build_governance_experience(scoped)


_cj_service: CitizenJourneyMetricService | None = None


def cj_metric_service() -> CitizenJourneyMetricService:
    global _cj_service
    if _cj_service is None:
        _cj_service = CitizenJourneyMetricService()
    return _cj_service
