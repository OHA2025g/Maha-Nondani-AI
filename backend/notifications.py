"""In-app notifications centre."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from db import db
from auth import get_current_user

notifications_router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@notifications_router.get("")
async def list_notifications(user=Depends(get_current_user)):
    email = user.get("email")
    rows = await db.notifications.find({"user_email": email}, {"_id": 0}).sort("ts", -1).to_list(100)
    unread = sum(1 for r in rows if not r.get("read"))
    return {"notifications": rows, "unread": unread}


@notifications_router.post("/{nid}/read")
async def mark_read(nid: str, user=Depends(get_current_user)):
    res = await db.notifications.update_one(
        {"id": nid, "user_email": user.get("email")},
        {"$set": {"read": True}},
    )
    if res.matched_count == 0:
        raise HTTPException(404, "Notification not found")
    return {"status": "ok"}


@notifications_router.post("/read-all")
async def mark_all_read(user=Depends(get_current_user)):
    await db.notifications.update_many(
        {"user_email": user.get("email"), "read": False},
        {"$set": {"read": True}},
    )
    return {"status": "ok"}


async def notify(user_email: str, title: str, body: str, case_id: str | None = None):
    await db.notifications.insert_one({
        "id": str(uuid.uuid4()),
        "user_email": user_email,
        "title": title,
        "body": body,
        "case_id": case_id,
        "read": False,
        "ts": datetime.now(timezone.utc).isoformat(),
    })
