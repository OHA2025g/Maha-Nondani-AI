"""Citizen Journey KPI HTTP API."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from auth import get_current_user
from cj_metric_service import cj_metric_service
from metric_errors import MetricError
from rbac import parse_perspective

cj_router = APIRouter(prefix="/api/citizen-journey", tags=["citizen-journey"])


def _params(request: Request) -> dict:
    return dict(request.query_params)


async def _call(coro):
    try:
        return await coro
    except MetricError as exc:
        raise exc.to_http() from exc


@cj_router.get("/filters")
async def cj_filters(user=Depends(get_current_user)):
    return await _call(cj_metric_service().filter_schema(user))


@cj_router.get("/kpis")
async def cj_list_kpis(
    module: str | None = Query(None, description="Module id M1–M15"),
    family: str | None = Query(None),
    q: str | None = Query(None),
    user=Depends(get_current_user),
):
    return await _call(cj_metric_service().list_kpis(user, module=module, family=family, q=q))


@cj_router.get("/kpis/{kpi_id}")
async def cj_get_kpi(
    kpi_id: str,
    user=Depends(get_current_user),
):
    return await _call(cj_metric_service().get_kpi(user, kpi_id))


@cj_router.get("/kpis/{kpi_id}/summary")
async def cj_summary(
    request: Request,
    kpi_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().summary(user, kpi_id, _params(request), perspective))


@cj_router.get("/kpis/{kpi_id}/series")
async def cj_series(
    request: Request,
    kpi_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().series(user, kpi_id, _params(request), perspective))


@cj_router.get("/kpis/{kpi_id}/breakdown")
async def cj_breakdown(
    request: Request,
    kpi_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().breakdown(user, kpi_id, _params(request), perspective))


@cj_router.get("/stages")
async def cj_stages(user=Depends(get_current_user)):
    return await _call(cj_metric_service().stages(user))


@cj_router.get("/journeys/{journey_id}/path")
async def cj_journey_path(journey_id: str, user=Depends(get_current_user)):
    return await _call(cj_metric_service().journey_path(user, journey_id))


@cj_router.get("/data-quality")
async def cj_data_quality(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().dq_report(user, _params(request), perspective))


@cj_router.get("/events/catalogue")
async def cj_event_catalogue(user=Depends(get_current_user)):
    return await _call(cj_metric_service().event_catalogue(user))


@cj_router.get("/stages/drill")
async def cj_stage_drill_all(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().stage_drill_all(user, _params(request), perspective))


@cj_router.get("/stages/{stage_slug}/drill")
async def cj_stage_drill_one(
    request: Request,
    stage_slug: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().stage_drill_one(user, stage_slug, _params(request), perspective))


@cj_router.get("/experiences/digital")
async def cj_experience_digital(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().experience_digital(user, _params(request), perspective))


@cj_router.get("/experiences/payment")
async def cj_experience_payment(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().experience_payment(user, _params(request), perspective))


@cj_router.get("/experiences/appointment")
async def cj_experience_appointment(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().experience_appointment(user, _params(request), perspective))


@cj_router.get("/experiences/support")
async def cj_experience_support(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().experience_support(user, _params(request), perspective))


@cj_router.get("/experiences/grievance")
async def cj_experience_grievance(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().experience_grievance(user, _params(request), perspective))


@cj_router.get("/experiences/satisfaction")
async def cj_experience_satisfaction(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().experience_satisfaction(user, _params(request), perspective))


@cj_router.get("/experiences/language")
async def cj_experience_language(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().experience_language(user, _params(request), perspective))


@cj_router.get("/experiences/mining")
async def cj_experience_mining(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().experience_mining(user, _params(request), perspective))


@cj_router.get("/experiences/incidents")
async def cj_experience_incidents(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().experience_incidents(user, _params(request), perspective))


@cj_router.get("/experiences/improvement")
async def cj_experience_improvement(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().experience_improvement(user, _params(request), perspective))


@cj_router.get("/experiences/data-quality")
async def cj_experience_data_quality(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().experience_data_quality(user, _params(request), perspective))


@cj_router.get("/experiences/governance")
async def cj_experience_governance(
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().experience_governance(user, _params(request), perspective))


@cj_router.get("/modules")
async def cj_list_modules(user=Depends(get_current_user)):
    return await _call(cj_metric_service().list_modules(user))


@cj_router.get("/modules/{module_id}/dashboard")
async def cj_module_dashboard(
    request: Request,
    module_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(cj_metric_service().module_dashboard(user, module_id, _params(request), perspective))
