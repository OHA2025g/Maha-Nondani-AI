"""Generic Metric Intelligence HTTP layer — delegates to MetricService."""
from __future__ import annotations

import io
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from auth import get_current_user
from db import db
from metric_errors import MetricError
from metric_service import metric_service
from notifications import notify
from rbac import parse_perspective

metric_intel_router = APIRouter(prefix="/api/metrics", tags=["metric-intelligence"])


def _params(request: Request, extra: dict | None = None) -> dict:
    raw = dict(request.query_params)
    if extra:
        for k, v in extra.items():
            if v is not None:
                raw[k] = v
    return raw


async def _call(coro):
    try:
        return await coro
    except MetricError as exc:
        raise exc.to_http() from exc


@metric_intel_router.get("")
async def list_metrics(
    domain: str | None = Query(None),
    module: str | None = Query(None),
    q: str | None = Query(None),
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().list_metrics(user, domain=domain, module=module, q=q))


@metric_intel_router.get("/report-draft")
async def metric_report_draft(user=Depends(get_current_user)):
    rows = await db.report_drafts.find({"user_email": user.get("email")}, {"_id": 0}).sort("ts", -1).to_list(50)
    return {"items": rows}


@metric_intel_router.get("/{metric_id}")
async def get_metric(
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().get_metric(user, metric_id))


@metric_intel_router.get("/{metric_id}/summary")
async def metric_summary(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().summary(user, metric_id, _params(request), perspective))


@metric_intel_router.get("/{metric_id}/series")
async def metric_series(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().series(user, metric_id, _params(request), perspective))


@metric_intel_router.get("/{metric_id}/breakdown")
async def metric_breakdown(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().breakdown(user, metric_id, _params(request), perspective))


@metric_intel_router.get("/{metric_id}/geo")
async def metric_geo(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().geo(user, metric_id, _params(request), perspective))


@metric_intel_router.get("/{metric_id}/distribution")
async def metric_distribution(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().distribution(user, metric_id, _params(request), perspective))


@metric_intel_router.get("/{metric_id}/drivers")
async def metric_drivers(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().drivers(user, metric_id, _params(request), perspective))


@metric_intel_router.get("/{metric_id}/exceptions")
async def metric_exceptions(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().exceptions(user, metric_id, _params(request), perspective))


@metric_intel_router.get("/{metric_id}/evidence")
async def metric_evidence(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().evidence(user, metric_id, _params(request), perspective))


@metric_intel_router.get("/{metric_id}/lineage")
async def metric_lineage(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().lineage(user, metric_id, _params(request), perspective))


@metric_intel_router.get("/{metric_id}/related")
async def metric_related(metric_id: str, user=Depends(get_current_user)):
    return await _call(metric_service().related(user, metric_id))


@metric_intel_router.get("/{metric_id}/compare")
async def metric_compare(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().compare(user, metric_id, _params(request), perspective))


class NarrativeBody(BaseModel):
    fy: str | None = None
    geoLevel: str | None = None
    geoKey: str | None = None
    lang: str = "en"


@metric_intel_router.post("/{metric_id}/narrative")
async def metric_narrative(
    metric_id: str,
    body: NarrativeBody | None = None,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    payload = (body.model_dump() if body else {}) | {"lang": (body.lang if body else "en")}
    return await _call(metric_service().narrative(user, metric_id, payload, perspective))


class ActionBody(BaseModel):
    title: str | None = None
    note: str | None = None
    severity: str = "High"
    district: str | None = None
    division: str | None = None


class ReviewBody(BaseModel):
    case_id: str | None = None
    network_id: str | None = None
    decision: str
    reason: str
    override_reason: str | None = None
    district: str | None = None
    division: str | None = None


@metric_intel_router.post("/{metric_id}/actions")
async def metric_action(
    metric_id: str,
    body: ActionBody,
    user=Depends(get_current_user),
):
    return await _call(metric_service().action(user, metric_id, body))


@metric_intel_router.post("/{metric_id}/review")
async def metric_review(
    metric_id: str,
    body: ReviewBody,
    user=Depends(get_current_user),
):
    return await _call(metric_service().review(user, metric_id, body))


async def _metric_export(request, metric_id, user, perspective, fmt: str):
    data, canonical, media, filename = await _call(
        metric_service().export_pack(user, metric_id, _params(request), perspective, fmt)
    )
    return StreamingResponse(
        io.BytesIO(data),
        media_type=media,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@metric_intel_router.get("/{metric_id}/export.csv")
async def metric_export_csv(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _metric_export(request, metric_id, user, perspective, "csv")


@metric_intel_router.get("/{metric_id}/export.xlsx")
async def metric_export_xlsx(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _metric_export(request, metric_id, user, perspective, "xlsx")


@metric_intel_router.get("/{metric_id}/export.pdf")
async def metric_export_pdf(
    request: Request,
    metric_id: str,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _metric_export(request, metric_id, user, perspective, "pdf")


class SimBody(BaseModel):
    sro_code: str | None = None
    added_staff: int = 0
    added_counters: int = 0
    extended_hours: int = 0
    redistribute: bool = False
    zone_code: str | None = None
    proposed_change_pct: float = 0.0


@metric_intel_router.post("/{metric_id}/simulate")
async def metric_simulate(
    metric_id: str,
    body: SimBody,
    request: Request,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    return await _call(metric_service().simulate(user, metric_id, body, _params(request), perspective))


class AlertBody(BaseModel):
    threshold: float | None = None
    direction: str = "above"
    note: str | None = None


class ReportBody(BaseModel):
    pack: str = "draft"


@metric_intel_router.post("/{metric_id}/alerts")
async def metric_set_alert(
    metric_id: str,
    body: AlertBody,
    user=Depends(get_current_user),
):
    rec = await _call(metric_service().get_metric(user, metric_id))
    doc = {
        "id": str(uuid.uuid4()),
        "metric_id": rec["id"],
        "user_email": user.get("email"),
        "threshold": body.threshold,
        "direction": body.direction,
        "note": body.note,
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    await db.metric_alerts.insert_one(dict(doc))
    await notify(
        user.get("email"),
        f"Alert set for {rec['id']}",
        f"Threshold {body.direction} {body.threshold}",
        case_id=rec["id"],
    )
    return {"status": "ok", "alert": doc}


@metric_intel_router.post("/{metric_id}/report-items")
async def metric_add_to_report(
    metric_id: str,
    body: ReportBody,
    user=Depends(get_current_user),
):
    rec = await _call(metric_service().get_metric(user, metric_id))
    doc = {
        "id": str(uuid.uuid4()),
        "metric_id": rec["id"],
        "label": rec.get("label") or rec["id"],
        "user_email": user.get("email"),
        "pack": body.pack or "draft",
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    await db.report_drafts.insert_one(dict(doc))
    return {"status": "ok", "item": doc}
