"""Immutable audit trail and data-access logging."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Query
from db import db
from auth import get_current_user
from rbac import require_perm


audit_router = APIRouter(prefix="/api/audit", tags=["audit"])


async def log_event(
    *,
    actor: dict | None,
    action: str,
    resource: str,
    resource_id: str | None = None,
    meta: dict | None = None,
    ip: str | None = None,
):
    doc = {
        "id": str(uuid.uuid4()),
        "ts": datetime.now(timezone.utc).isoformat(),
        "actor_id": str(actor.get("_id")) if actor else None,
        "actor_email": actor.get("email") if actor else None,
        "actor_role": actor.get("role") if actor else None,
        "action": action,
        "resource": resource,
        "resource_id": resource_id,
        "meta": meta or {},
        "ip": ip,
    }
    await db.audit_events.insert_one(doc)
    return doc


@audit_router.get("/events")
async def list_events(
    action: str | None = None,
    resource: str | None = None,
    limit: int = Query(100, le=500),
    user=Depends(get_current_user),
):
    if user.get("role") != "IGR-HQ":
        require_perm(user, "executive", "export")
    q: dict[str, Any] = {}
    if action:
        q["action"] = action
    if resource:
        q["resource"] = resource
    rows = await db.audit_events.find(q, {"_id": 0}).sort("ts", -1).to_list(limit)
    return {"events": rows, "count": len(rows)}


@audit_router.get("/export")
async def export_events(user=Depends(get_current_user)):
    require_perm(user, "executive", "export")
    rows = await db.audit_events.find({}, {"_id": 0}).sort("ts", -1).to_list(2000)
    await log_event(actor=user, action="export", resource="audit_events", meta={"count": len(rows)})
    lines = ["ts,actor_email,actor_role,action,resource,resource_id"]
    for r in rows:
        lines.append(
            f"{r.get('ts')},{r.get('actor_email')},{r.get('actor_role')},{r.get('action')},{r.get('resource')},{r.get('resource_id') or ''}"
        )
    return {"csv": "\n".join(lines), "count": len(rows)}
