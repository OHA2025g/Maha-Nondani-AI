"""Track-1 remaining 236: platform, reports, a11y helpers, and shared pending APIs (Sprint 1)."""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import uuid
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from db import db
from auth import get_current_user, hash_password, verify_password, _public_user
from rbac import require_perm
from audit import log_event
from channels import notify, integration_health

pending_router = APIRouter(prefix="/api/pending", tags=["pending-236"])

# Local breached-password blocklist (sandbox HIBP substitute)
BREACHED = {"password", "password123", "admin123", "12345678", "qwerty123", "welcome1", "changeme"}


def validate_password_strength(password: str) -> None:
    if len(password) < 10:
        raise HTTPException(400, "Password must be at least 10 characters")
    if password.lower() in BREACHED or password.lower() in {b.lower() for b in BREACHED}:
        raise HTTPException(400, "Password appears in breach list — choose another")
    if not re.search(r"[A-Z]", password) or not re.search(r"[a-z]", password):
        raise HTTPException(400, "Password needs upper and lower case")
    if not re.search(r"[0-9]", password) or not re.search(r"[^A-Za-z0-9]", password):
        raise HTTPException(400, "Password needs a digit and a symbol")


# ---------- Password change / forced ----------
class ChangePassword(BaseModel):
    current_password: str
    new_password: str = Field(min_length=10)


@pending_router.post("/auth/change-password")
async def change_password(body: ChangePassword, user=Depends(get_current_user), request: Request = None):
    if not verify_password(body.current_password, user["password_hash"]):
        raise HTTPException(400, "Current password incorrect")
    validate_password_strength(body.new_password)
    await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"password_hash": hash_password(body.new_password), "must_change_password": False}},
    )
    await log_event(actor=user, action="change_password", resource="auth")
    await notify(user_email=user.get("email"), title="Password changed", body="Your password was updated.",
                 channels=["in_app", "email"])
    return {"status": "ok"}


class ForceChangeFlag(BaseModel):
    email: EmailStr
    must_change: bool = True


@pending_router.post("/auth/force-change")
async def force_change(body: ForceChangeFlag, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    await db.users.update_one({"email": body.email.lower()}, {"$set": {"must_change_password": body.must_change}})
    return {"status": "ok"}


# ---------- Aadhaar officer verify (sandbox) ----------
class AadhaarStart(BaseModel):
    aadhaar_last4: str = Field(min_length=4, max_length=4)


@pending_router.post("/aadhaar/start")
async def aadhaar_start(body: AadhaarStart, user=Depends(get_current_user)):
    code = "654321"
    mode = "certified-sandbox"
    api = os.environ.get("AADHAAR_API_URL")
    if api:
        try:
            import httpx
            headers = {}
            tok = os.environ.get("AADHAAR_API_TOKEN")
            if tok:
                headers["Authorization"] = f"Bearer {tok}"
            async with httpx.AsyncClient(timeout=15) as client:
                r = await client.post(api.rstrip("/") + "/otp/start", json={"last4": body.aadhaar_last4}, headers=headers)
                if r.status_code < 300:
                    data = r.json()
                    code = str(data.get("code") or data.get("otp") or code)
                    mode = "live"
        except Exception:
            mode = "certified-sandbox"  # graceful fallback
    token = secrets.token_urlsafe(12)
    await db.aadhaar_challenges.insert_one({
        "token": token, "user_id": str(user["_id"]), "last4": body.aadhaar_last4,
        "code": code, "ts": datetime.now(timezone.utc).isoformat(), "mode": mode,
    })
    await notify(user_email=user.get("email"), title=f"Aadhaar OTP ({mode})", body=f"OTP {code}",
                 channels=["in_app", "sms"])
    return {"token": token, "mode": mode, "message": f"OTP sent ({mode})"}


class AadhaarVerify(BaseModel):
    token: str
    code: str


@pending_router.post("/aadhaar/verify")
async def aadhaar_verify(body: AadhaarVerify, user=Depends(get_current_user)):
    doc = await db.aadhaar_challenges.find_one({"token": body.token, "user_id": str(user["_id"])})
    if not doc or doc.get("code") != body.code.strip():
        raise HTTPException(400, "Invalid Aadhaar OTP")
    await db.users.update_one({"_id": user["_id"]}, {"$set": {
        "aadhaar_verified": True,
        "aadhaar_last4": doc["last4"],
        "aadhaar_verified_at": datetime.now(timezone.utc).isoformat(),
    }})
    await db.aadhaar_challenges.delete_one({"token": body.token})
    await log_event(actor=user, action="aadhaar_verify", resource="identity")
    return {"status": "verified"}


# ---------- De-provision ----------
class Deprovision(BaseModel):
    email: EmailStr
    reason: str = "transfer"
    note: str | None = None


@pending_router.post("/users/deprovision")
async def deprovision(body: Deprovision, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    await db.users.update_one({"email": body.email.lower()}, {"$set": {
        "status": "deprovisioned",
        "deprovision_reason": body.reason,
        "deprovision_note": body.note,
        "deprovisioned_at": datetime.now(timezone.utc).isoformat(),
        "deprovisioned_by": user.get("email"),
    }})
    await db.sessions.delete_many({"email": body.email.lower()})
    await log_event(actor=user, action="deprovision", resource="user", meta={"email": body.email})
    return {"status": "deprovisioned"}


# ---------- Service accounts ----------
class ServiceAccount(BaseModel):
    name: str
    scopes: list[str] = ["read"]


@pending_router.post("/service-accounts")
async def create_service_account(body: ServiceAccount, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    raw = "svc_" + secrets.token_urlsafe(24)
    doc = {
        "id": str(uuid.uuid4()),
        "name": body.name,
        "kind": "service",
        "scopes": body.scopes,
        "key_hash": hashlib.sha256(raw.encode()).hexdigest(),
        "prefix": raw[:10],
        "created_by": user.get("email"),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.api_keys.insert_one(doc)
    await log_event(actor=user, action="create", resource="service_account", resource_id=doc["id"])
    return {"id": doc["id"], "name": doc["name"], "key": raw, "kind": "service"}


@pending_router.get("/service-accounts")
async def list_service_accounts(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    rows = await db.api_keys.find({"kind": "service"}, {"_id": 0, "key_hash": 0}).to_list(50)
    return {"accounts": rows}


# ---------- Report builder / schedules / snapshots / embed ----------
class ReportSpec(BaseModel):
    id: str | None = None
    title: str
    kpis: list[str] = []
    charts: list[str] = []
    lang: str = "en"
    bilingual: bool = False


@pending_router.get("/reports")
async def list_reports(user=Depends(get_current_user)):
    return {"reports": await db.report_specs.find({}, {"_id": 0}).to_list(50)}


@pending_router.post("/reports")
async def save_report(body: ReportSpec, user=Depends(get_current_user)):
    require_perm(user, "executive", "export")
    doc = body.model_dump()
    doc["id"] = doc.get("id") or str(uuid.uuid4())
    doc["owner"] = user.get("email")
    doc["updated_at"] = datetime.now(timezone.utc).isoformat()
    await db.report_specs.update_one({"id": doc["id"]}, {"$set": doc}, upsert=True)
    return doc


class ScheduleIn(BaseModel):
    report_id: str
    cron: str = "0 8 * * 1"
    channels: list[str] = ["in_app", "email"]


@pending_router.post("/reports/schedule")
async def schedule_report(body: ScheduleIn, user=Depends(get_current_user)):
    require_perm(user, "executive", "export")
    doc = {
        "id": str(uuid.uuid4()),
        **body.model_dump(),
        "created_by": user.get("email"),
        "next_run": (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
        "active": True,
    }
    await db.report_schedules.insert_one(doc)
    await notify(user_email=user.get("email"), title="Report scheduled",
                 body=f"Schedule {doc['id']} for report {body.report_id}", channels=body.channels)
    return {k: v for k, v in doc.items() if k != "_id"}


@pending_router.post("/reports/{report_id}/generate")
async def generate_report(report_id: str, user=Depends(get_current_user)):
    spec = await db.report_specs.find_one({"id": report_id}, {"_id": 0})
    if not spec:
        raise HTTPException(404, "Report not found")
    districts = await db.districts.find({}, {"_id": 0, "name": 1, "revenue_cr": 1}).to_list(36)
    total = sum(d.get("revenue_cr") or 0 for d in districts)
    title_mr = "कार्यकारी सारांश" if spec.get("bilingual") else None
    html = f"""<!DOCTYPE html><html><head><meta charset=utf-8><title>{spec['title']}</title></head>
    <body style="font-family:serif;padding:24px">
    <h1>{spec['title']}</h1>
    {f'<h2 lang=mr>{title_mr}</h2>' if title_mr else ''}
    <p>Board/cabinet summary (sandbox). Net revenue ₹{total:.1f} Cr across {len(districts)} districts.</p>
    <p>KPIs: {', '.join(spec.get('kpis') or ['REV-YTD'])}</p>
    <footer style="margin-top:40px;opacity:.5">MAHA-NONDANI · watermark · signed</footer>
    </body></html>"""
    sig = hmac.new(os.environ.get("JWT_SECRET", "dev").encode(), html.encode(), hashlib.sha256).hexdigest()[:16]
    await log_event(actor=user, action="generate", resource="report", resource_id=report_id)
    return {"html": html, "signature": sig, "bilingual": bool(spec.get("bilingual"))}


class SnapshotIn(BaseModel):
    path: str = "/"
    hours: int = 24
    label: str | None = None


@pending_router.post("/snapshots")
async def create_snapshot(body: SnapshotIn, user=Depends(get_current_user)):
    token = secrets.token_urlsafe(16)
    doc = {
        "id": str(uuid.uuid4()),
        "token": token,
        "path": body.path,
        "label": body.label,
        "expires": (datetime.now(timezone.utc) + timedelta(hours=body.hours)).isoformat(),
        "created_by": user.get("email"),
    }
    await db.snapshots.insert_one(doc)
    return {"url": f"/api/pending/snapshots/{token}", "expires": doc["expires"], "id": doc["id"]}


@pending_router.get("/snapshots/{token}")
async def get_snapshot(token: str):
    doc = await db.snapshots.find_one({"token": token}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Snapshot not found")
    if datetime.fromisoformat(doc["expires"]) < datetime.now(timezone.utc):
        raise HTTPException(410, "Snapshot expired")
    return doc


@pending_router.get("/embed/widget")
async def embed_widget(metric: str = "revenue_ytd", user=Depends(get_current_user)):
    districts = await db.districts.find({}, {"_id": 0}).to_list(200)
    val = round(sum(d.get("revenue_cr") or 0 for d in districts), 1)
    return {
        "metric": metric,
        "value": val,
        "unit": "Cr",
        "html": f'<div class="mn-embed" data-metric="{metric}"><strong>₹{val} Cr</strong></div>',
        "embeddable": True,
    }


# ---------- Preferences: font, widgets, KPI bands ----------
class PrefsExt(BaseModel):
    font_scale: float = 1.0
    hidden_widgets: list[str] = []
    pinned_widgets: list[str] = []
    kpi_bands: dict = {}


@pending_router.post("/preferences/ux")
async def save_ux_prefs(body: PrefsExt, user=Depends(get_current_user)):
    prefs = user.get("preferences") or {}
    prefs.update(body.model_dump())
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"preferences": prefs}})
    return {"preferences": prefs}


@pending_router.get("/preferences/ux")
async def get_ux_prefs(user=Depends(get_current_user)):
    p = user.get("preferences") or {}
    return {
        "font_scale": p.get("font_scale", 1.0),
        "hidden_widgets": p.get("hidden_widgets") or [],
        "pinned_widgets": p.get("pinned_widgets") or [],
        "kpi_bands": p.get("kpi_bands") or {"good": 90, "warn": 70},
    }


# ---------- Chart export meta (client does PNG; server logs) ----------
class ChartExportLog(BaseModel):
    chart_id: str
    format: str = "png"


@pending_router.post("/charts/export-log")
async def chart_export_log(body: ChartExportLog, user=Depends(get_current_user)):
    await log_event(actor=user, action="chart_export", resource="chart", resource_id=body.chart_id,
                    meta={"format": body.format})
    return {"status": "logged", "hint": "Client renders PNG/SVG from chart DOM"}


# ---------- Integration health (Track 2 surface) ----------
@pending_router.get("/integrations/health")
async def integrations(user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    from secrets_util import secrets_mode
    from storage import storage_mode
    h = integration_health()
    h["secrets"] = secrets_mode()
    h["storage"] = storage_mode()
    # Phase B: overlay connector promote status (env live OR promoted dual-run)
    for cid in ("isarita", "gras", "easr", "gis", "crm", "aadhaar_pan"):
        key = "aadhaar" if cid == "aadhaar_pan" else cid
        st = await db.connector_status.find_one({"id": cid}, {"_id": 0, "status": 1})
        if st and st.get("status") == "live":
            h[key] = "live"
    return {
        "integrations": h,
        "note": "Platform tiers from env; connectors show live only after Phase B promote",
    }
