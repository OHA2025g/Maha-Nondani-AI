"""Shared case / workflow engine for priority actions, risk, fraud, refunds."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from db import db
from auth import get_current_user
from rbac import require_perm, effective_scope, parse_perspective
from audit import log_event

cases_router = APIRouter(prefix="/api/cases", tags=["cases"])

STATUSES = ["Open", "Assigned", "In Review", "Confirmed", "Cleared", "Closed", "Escalated"]
TRANSITIONS = {
    "Open": ["Assigned", "In Review", "Closed"],
    "Assigned": ["In Review", "Escalated", "Closed"],
    "In Review": ["Confirmed", "Cleared", "Escalated", "Closed"],
    "Confirmed": ["Closed", "Escalated"],
    "Cleared": ["Closed"],
    "Escalated": ["Assigned", "In Review", "Closed"],
    "Closed": [],
}


class CreateCase(BaseModel):
    title: str
    module: str = "executive"
    severity: str = "High"
    division: str | None = None
    district: str | None = None
    metric: str | None = None
    owner: str | None = None
    due_days: int = 7
    notes: str | None = None


class AssignCase(BaseModel):
    assignee: str
    note: str | None = None


class TransitionCase(BaseModel):
    status: str
    note: str | None = None


class CommentCase(BaseModel):
    body: str = Field(min_length=1)


class BulkAction(BaseModel):
    case_ids: list[str]
    action: str
    assignee: str | None = None
    status: str | None = None
    note: str | None = None


class ApproveCase(BaseModel):
    decision: str = "approve"
    note: str | None = None


class RouteRule(BaseModel):
    id: str | None = None
    module: str = "risk"
    severity: str | None = None
    district: str | None = None
    assign_to: str
    active: bool = True


def _public(c: dict) -> dict:
    return {k: v for k, v in c.items() if k != "_id"}


async def _fire_webhooks(event: str, payload: dict):
    hooks = await db.webhooks.find({"active": True}, {"_id": 0}).to_list(50)
    for h in hooks:
        await db.webhook_deliveries.insert_one({
            "id": str(uuid.uuid4()),
            "url": h.get("url"),
            "event": event,
            "payload": payload,
            "ts": datetime.now(timezone.utc).isoformat(),
            "status": "sandbox_delivered",
        })


async def ensure_case_indexes():
    await db.cases.create_index("id", unique=True)
    await db.cases.create_index([("module", 1), ("status", 1)])
    await db.notifications.create_index([("user_email", 1), ("read", 1)])


async def create_case_doc(body: CreateCase, actor: dict) -> dict:
    now = datetime.now(timezone.utc)
    needs_checker = body.severity in ("Critical", "High") and body.module in ("risk", "refund", "fraud")
    rules = await db.routing_rules.find({"active": True, "module": body.module}, {"_id": 0}).to_list(50)
    assignee = None
    for r in rules:
        if r.get("severity") and r["severity"] != body.severity:
            continue
        if r.get("district") and r["district"] != body.district:
            continue
        assignee = r.get("assign_to")
        break
    doc = {
        "id": str(uuid.uuid4()),
        "title": body.title,
        "module": body.module,
        "severity": body.severity,
        "division": body.division,
        "district": body.district,
        "metric": body.metric,
        "status": "Assigned" if assignee else "Open",
        "owner": body.owner,
        "assignee": assignee,
        "created_by": actor.get("email"),
        "maker": actor.get("email"),
        "checker": None,
        "needs_checker": needs_checker,
        "approval_status": "pending_checker" if needs_checker else None,
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
        "due_at": (now + timedelta(days=body.due_days)).isoformat(),
        "sla_hours": body.due_days * 24,
        "stage_entered_at": now.isoformat(),
        "time_in_stage": {},
        "notes": body.notes or "",
        "comments": [],
        "history": [{"ts": now.isoformat(), "action": "created", "by": actor.get("email"), "status": "Open"}],
    }
    await db.cases.insert_one(doc)
    await log_event(actor=actor, action="create", resource="case", resource_id=doc["id"], meta={"title": body.title})
    await _fire_webhooks("case.created", {"id": doc["id"], "module": body.module})
    return _public(doc)


@cases_router.get("")
async def list_cases(
    module: str | None = None,
    status: str | None = None,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    require_perm(user, "cases", "read")
    scope = effective_scope(user, perspective)
    q = {}
    if module:
        q["module"] = module
    if status:
        q["status"] = status
    rows = await db.cases.find(q, {"_id": 0}).sort("updated_at", -1).to_list(500)
    if scope.get("role") == "DIG" and scope.get("division"):
        rows = [r for r in rows if r.get("division") == scope["division"] or not r.get("division")]
    elif scope.get("role") in ("JDR", "SRO") and scope.get("district"):
        rows = [r for r in rows if r.get("district") == scope["district"] or not r.get("district")]
    return {"cases": rows, "count": len(rows)}


@cases_router.post("")
async def create_case(body: CreateCase, user=Depends(get_current_user)):
    require_perm(user, "cases", "write")
    return await create_case_doc(body, user)


@cases_router.get("/meta/statuses")
async def statuses(user=Depends(get_current_user)):
    return {"statuses": STATUSES, "transitions": TRANSITIONS}


@cases_router.get("/analytics/sla")
async def sla_analytics(user=Depends(get_current_user)):
    require_perm(user, "cases", "read")
    rows = await db.cases.find({}, {"_id": 0, "status": 1, "time_in_stage": 1, "module": 1}).to_list(500)
    by_status = {}
    avg_tis: dict[str, list] = {}
    for r in rows:
        by_status[r.get("status")] = by_status.get(r.get("status"), 0) + 1
        for st, hrs in (r.get("time_in_stage") or {}).items():
            avg_tis.setdefault(st, []).append(hrs)
    return {
        "by_status": by_status,
        "avg_hours_in_stage": {k: round(sum(v) / len(v), 1) for k, v in avg_tis.items()},
        "count": len(rows),
    }


@cases_router.get("/routing-rules")
async def get_routing(user=Depends(get_current_user)):
    require_perm(user, "cases", "read")
    return {"rules": await db.routing_rules.find({}, {"_id": 0}).to_list(100)}


@cases_router.post("/routing-rules")
async def set_routing(body: RouteRule, user=Depends(get_current_user)):
    require_perm(user, "cases", "assign")
    doc = body.model_dump()
    doc["id"] = doc.get("id") or str(uuid.uuid4())
    await db.routing_rules.update_one({"id": doc["id"]}, {"$set": doc}, upsert=True)
    return doc


@cases_router.post("/bulk")
async def bulk_cases(body: BulkAction, user=Depends(get_current_user)):
    require_perm(user, "cases", "write")
    results = []
    for cid in body.case_ids:
        try:
            if body.action == "assign" and body.assignee:
                await assign_case(cid, AssignCase(assignee=body.assignee, note=body.note), user)
            elif body.action == "transition" and body.status:
                await transition_case(cid, TransitionCase(status=body.status, note=body.note), user)
            elif body.action == "escalate":
                await transition_case(cid, TransitionCase(status="Escalated", note=body.note or "Bulk escalate"), user)
            else:
                results.append({"id": cid, "ok": False})
                continue
            results.append({"id": cid, "ok": True})
        except HTTPException as e:
            results.append({"id": cid, "ok": False, "error": e.detail})
    await log_event(actor=user, action="bulk", resource="cases", meta={"n": len(body.case_ids), "action": body.action})
    return {"results": results}


@cases_router.get("/{case_id}")
async def get_case(case_id: str, user=Depends(get_current_user)):
    require_perm(user, "cases", "read")
    doc = await db.cases.find_one({"id": case_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Case not found")
    await log_event(actor=user, action="view", resource="case", resource_id=case_id)
    return doc


@cases_router.post("/{case_id}/assign")
async def assign_case(case_id: str, body: AssignCase, user=Depends(get_current_user)):
    require_perm(user, "cases", "assign")
    doc = await db.cases.find_one({"id": case_id})
    if not doc:
        raise HTTPException(404, "Case not found")
    now = datetime.now(timezone.utc).isoformat()
    hist = doc.get("history") or []
    hist.append({"ts": now, "action": "assigned", "by": user.get("email"), "assignee": body.assignee, "note": body.note})
    await db.cases.update_one(
        {"id": case_id},
        {"$set": {"assignee": body.assignee, "status": "Assigned", "updated_at": now, "history": hist}},
    )
    await db.notifications.insert_one({
        "id": str(uuid.uuid4()),
        "user_email": body.assignee,
        "title": f"Case assigned: {doc.get('title')}",
        "body": body.note or "You have been assigned a case.",
        "case_id": case_id,
        "read": False,
        "ts": now,
    })
    await log_event(actor=user, action="assign", resource="case", resource_id=case_id, meta={"assignee": body.assignee})
    return await db.cases.find_one({"id": case_id}, {"_id": 0})


@cases_router.post("/{case_id}/transition")
async def transition_case(case_id: str, body: TransitionCase, user=Depends(get_current_user)):
    require_perm(user, "cases", "write")
    doc = await db.cases.find_one({"id": case_id})
    if not doc:
        raise HTTPException(404, "Case not found")
    if doc.get("needs_checker") and doc.get("approval_status") == "pending_checker" and body.status in ("Confirmed", "Closed"):
        raise HTTPException(400, "Maker-checker approval required before this transition")
    cur = doc.get("status") or "Open"
    if body.status not in STATUSES:
        raise HTTPException(400, f"Invalid status {body.status}")
    if body.status not in TRANSITIONS.get(cur, []):
        raise HTTPException(400, f"Cannot transition {cur} → {body.status}")
    now = datetime.now(timezone.utc).isoformat()
    hist = doc.get("history") or []
    tis = doc.get("time_in_stage") or {}
    entered = doc.get("stage_entered_at")
    if entered:
        try:
            delta_h = (datetime.now(timezone.utc) - datetime.fromisoformat(entered.replace("Z", "+00:00"))).total_seconds() / 3600
            tis[cur] = round(tis.get(cur, 0) + delta_h, 2)
        except Exception:
            pass
    hist.append({"ts": now, "action": "transition", "by": user.get("email"), "from": cur, "to": body.status, "note": body.note})
    await db.cases.update_one({"id": case_id}, {"$set": {
        "status": body.status, "updated_at": now, "history": hist,
        "time_in_stage": tis, "stage_entered_at": now,
    }})
    await log_event(actor=user, action="transition", resource="case", resource_id=case_id, meta={"to": body.status})
    await _fire_webhooks("case.transition", {"id": case_id, "to": body.status})
    return await db.cases.find_one({"id": case_id}, {"_id": 0})


@cases_router.post("/{case_id}/approve")
async def approve_case(case_id: str, body: ApproveCase, user=Depends(get_current_user)):
    require_perm(user, "cases", "assign")
    doc = await db.cases.find_one({"id": case_id})
    if not doc:
        raise HTTPException(404, "Case not found")
    if user.get("email") == doc.get("maker"):
        raise HTTPException(400, "Checker must be a different officer (four-eyes)")
    now = datetime.now(timezone.utc).isoformat()
    hist = doc.get("history") or []
    hist.append({"ts": now, "action": body.decision, "by": user.get("email"), "note": body.note})
    updates = {
        "checker": user.get("email"),
        "approval_status": "approved" if body.decision == "approve" else "rejected",
        "updated_at": now,
        "history": hist,
        "needs_checker": False if body.decision == "approve" else True,
    }
    await db.cases.update_one({"id": case_id}, {"$set": updates})
    await log_event(actor=user, action=body.decision, resource="case", resource_id=case_id)
    return await db.cases.find_one({"id": case_id}, {"_id": 0})


@cases_router.post("/{case_id}/comments")
async def comment_case(case_id: str, body: CommentCase, user=Depends(get_current_user)):
    require_perm(user, "cases", "write")
    doc = await db.cases.find_one({"id": case_id})
    if not doc:
        raise HTTPException(404, "Case not found")
    now = datetime.now(timezone.utc).isoformat()
    comment = {"id": str(uuid.uuid4()), "by": user.get("email"), "ts": now, "body": body.body}
    comments = doc.get("comments") or []
    comments.append(comment)
    await db.cases.update_one({"id": case_id}, {"$set": {"comments": comments, "updated_at": now}})
    return comment
