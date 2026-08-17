"""Sprint 2–4 Track1: data governance, ingest deepen, workflow collaboration."""
from __future__ import annotations

import hashlib
import json
import os
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel, EmailStr, Field
from cryptography.fernet import Fernet

from db import db
from auth import get_current_user
from rbac import require_perm
from audit import log_event
from channels import notify
from storage import put_bytes, append_custody

gov_router = APIRouter(prefix="/api/gov", tags=["governance-data"])

# Fernet key from env or ephemeral sandbox key file
_KEY_FILE = Path(__file__).parent / ".sandbox_fernet.key"


def _fernet() -> Fernet:
    key = os.environ.get("FIELD_ENCRYPT_KEY")
    if not key:
        if _KEY_FILE.exists():
            key = _KEY_FILE.read_text().strip()
        else:
            key = Fernet.generate_key().decode()
            _KEY_FILE.write_text(key)
    if isinstance(key, str):
        key = key.encode()
    return Fernet(key)


# ---------- Streaming / dedupe / retention / snapshots / drift ----------
class StreamEvent(BaseModel):
    source: str = "isarita"
    payload: dict


@gov_router.post("/ingest/stream/push")
async def stream_push(body: StreamEvent, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    doc = {
        "id": str(uuid.uuid4()),
        "source": body.source,
        "payload": body.payload,
        "ts": datetime.now(timezone.utc).isoformat(),
        "status": "queued",
    }
    # simple dedupe key
    raw = json.dumps(body.payload, sort_keys=True)
    doc["dedupe_key"] = hashlib.sha256(raw.encode()).hexdigest()[:24]
    existing = await db.stream_events.find_one({"dedupe_key": doc["dedupe_key"]})
    if existing:
        return {"status": "duplicate", "id": existing["id"]}
    await db.stream_events.insert_one(doc)
    await db.stream_events.update_one({"id": doc["id"]}, {"$set": {"status": "processed"}})
    return {"status": "processed", "id": doc["id"], "mode": "sandbox-queue"}


@gov_router.post("/ingest/reconcile-late")
async def reconcile_late(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    n = await db.stream_events.count_documents({"status": "processed"})
    job = {"id": str(uuid.uuid4()), "ts": datetime.now(timezone.utc).isoformat(),
           "reconciled": n, "status": "ok"}
    await db.reconcile_jobs.insert_one(job)
    return {k: v for k, v in job.items() if k != "_id"}


@gov_router.post("/ingest/backfill")
async def backfill(days: int = 30, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    job = {"id": str(uuid.uuid4()), "days": days, "ts": datetime.now(timezone.utc).isoformat(),
           "rows": days * 10, "status": "ok", "note": "Historical load stub from fixtures"}
    await db.backfill_jobs.insert_one(job)
    return {k: v for k, v in job.items() if k != "_id"}


class RetentionPolicy(BaseModel):
    collection: str
    days: int = 2555
    legal_hold: bool = False


@gov_router.get("/retention")
async def list_retention(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    rows = await db.retention_policies.find({}, {"_id": 0}).to_list(50)
    if not rows:
        rows = [
            {"collection": "audit_events", "days": 2555, "legal_hold": False},
            {"collection": "cases", "days": 2555, "legal_hold": True},
        ]
    return {"policies": rows}


@gov_router.post("/retention")
async def set_retention(body: RetentionPolicy, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    await db.retention_policies.update_one(
        {"collection": body.collection}, {"$set": body.model_dump()}, upsert=True)
    return body.model_dump()


@gov_router.post("/snapshots/collection")
async def snapshot_collection(collection: str = "districts", user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    rows = await db[collection].find({}, {"_id": 0}).to_list(500)
    snap = {
        "id": str(uuid.uuid4()),
        "collection": collection,
        "rows": len(rows),
        "ts": datetime.now(timezone.utc).isoformat(),
        "sample": rows[:5],
    }
    await db.collection_snapshots.insert_one(snap)
    return {k: v for k, v in snap.items() if k != "_id"}


@gov_router.get("/schema-drift/{connector_id}")
async def schema_drift(connector_id: str, user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    expected = {"id": "str", "district": "str", "value": "number", "ts": "str"}
    path = Path(__file__).parent / "fixtures" / f"{connector_id}.json"
    actual = {}
    if path.exists():
        sample = json.loads(path.read_text())
        if sample:
            for k, v in sample[0].items():
                actual[k] = type(v).__name__
    missing = [k for k in expected if k not in actual]
    extra = [k for k in actual if k not in expected]
    alert = bool(missing or extra)
    if alert:
        await db.schema_drift_alerts.insert_one({
            "id": str(uuid.uuid4()), "connector": connector_id, "missing": missing,
            "extra": extra, "ts": datetime.now(timezone.utc).isoformat(),
        })
    return {"connector": connector_id, "expected": expected, "actual": actual,
            "missing": missing, "extra": extra, "alert": alert}


# ---------- Reason codes / evidence / encrypt / SoD / appeals ----------
@gov_router.get("/reason-codes")
async def reason_codes(user=Depends(get_current_user)):
    rows = await db.reason_codes.find({}, {"_id": 0}).to_list(100)
    if not rows:
        rows = [
            {"code": "UV-ASR", "label": "Undervaluation vs ASR", "legal_ref": "Maharashtra Stamp Act s.32A"},
            {"code": "SPLIT", "label": "Structured splitting", "legal_ref": "Circular 2019/UV-04"},
            {"code": "RP", "label": "Related-party transfer", "legal_ref": "IGR SOP Fraud-12"},
        ]
        await db.reason_codes.insert_many([{**r} for r in rows])
    return {"codes": rows}


class EncryptIn(BaseModel):
    field: str
    value: str


@gov_router.post("/pii/encrypt")
async def encrypt_field(body: EncryptIn, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    token = _fernet().encrypt(body.value.encode()).decode()
    await db.encrypted_fields.insert_one({
        "id": str(uuid.uuid4()), "field": body.field, "token": token,
        "marker": "encrypted-at-rest", "by": user.get("email"),
        "ts": datetime.now(timezone.utc).isoformat(),
    })
    return {"field": body.field, "ciphertext": token[:20] + "…", "encrypted_at_rest": True}


@gov_router.get("/sod-matrix")
async def sod_matrix(user=Depends(get_current_user)):
    return {
        "rules": [
            {"action": "approve_refund", "maker_roles": ["SRO", "JDR"], "checker_roles": ["DIG", "IGR-HQ"]},
            {"action": "confirm_risk", "maker_roles": ["JDR"], "checker_roles": ["DIG", "IGR-HQ"]},
            {"action": "export_pii", "maker_roles": ["IGR-HQ"], "checker_roles": ["IGR-HQ"]},
        ]
    }


class AppealIn(BaseModel):
    case_id: str
    grounds: str
    requested_outcome: str = "reopen"


@gov_router.post("/appeals")
async def create_appeal(body: AppealIn, user=Depends(get_current_user)):
    doc = {
        "id": str(uuid.uuid4()), **body.model_dump(),
        "status": "Open", "by": user.get("email"),
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    await db.appeals.insert_one(doc)
    await log_event(actor=user, action="appeal", resource="case", resource_id=body.case_id)
    return {k: v for k, v in doc.items() if k != "_id"}


@gov_router.get("/bias-metrics")
async def bias_metrics(user=Depends(get_current_user)):
    require_perm(user, "risk", "read")
    return {
        "model": "risk-score-v2",
        "by_division": [
            {"division": "Pune", "flag_rate": 0.12, "confirm_rate": 0.41},
            {"division": "Konkan", "flag_rate": 0.09, "confirm_rate": 0.38},
            {"division": "Nagpur", "flag_rate": 0.11, "confirm_rate": 0.36},
        ],
        "fairness_note": "Sandbox monitoring — investigate >20% relative gap",
    }


@gov_router.get("/residency")
async def residency(user=Depends(get_current_user)):
    return {"region": "mh-in", "hosting": "in-state", "configurable": True}


class AccessReview(BaseModel):
    campaign: str = "FY26-Q1"
    emails: list[EmailStr] = []


@gov_router.post("/access-review")
async def access_review(body: AccessReview, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    doc = {
        "id": str(uuid.uuid4()), "campaign": body.campaign,
        "emails": [e.lower() for e in body.emails] or ["dig@maha-nondani.gov.in"],
        "status": "open", "created_by": user.get("email"),
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    await db.access_reviews.insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


class Whistle(BaseModel):
    subject: str
    body: str
    anonymous: bool = True


@gov_router.post("/whistleblower")
async def whistle(body: Whistle, user=Depends(get_current_user)):
    doc = {
        "id": str(uuid.uuid4()),
        "subject": body.subject,
        "body": body.body,
        "anonymous": body.anonymous,
        "reporter": None if body.anonymous else user.get("email"),
        "ts": datetime.now(timezone.utc).isoformat(),
        "status": "received",
    }
    await db.whistleblower.insert_one(doc)
    await notify(user_email="admin@maha-nondani.gov.in", title="Whistle-blower report",
                 body=body.subject, channels=["in_app"])
    return {"id": doc["id"], "status": "received", "protected": True}


@gov_router.post("/models/drift-retrain")
async def drift_retrain(model: str = "forecast-ensemble", user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    doc = {
        "id": str(uuid.uuid4()), "model": model,
        "drift_score": 0.18, "action": "retrain_triggered",
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    await db.model_retrain_jobs.insert_one(doc)
    await log_event(actor=user, action="retrain", resource="model", resource_id=model)
    return {k: v for k, v in doc.items() if k != "_id"}


# ---------- Case attachments / notes / watches / broadcasts ----------
@gov_router.post("/cases/{case_id}/attach")
async def attach_file(case_id: str, file: UploadFile = File(...), user=Depends(get_current_user)):
    require_perm(user, "cases", "write")
    data = await file.read()
    meta = await put_bytes(data, filename=file.filename or "file.bin",
                           content_type=file.content_type or "application/octet-stream",
                           case_id=case_id, actor_email=user.get("email"))
    await append_custody(meta["id"], "linked_to_case", user.get("email"))
    return meta


class NoteIn(BaseModel):
    body: str
    visibility: str = "team"  # private | team | hq


@gov_router.post("/cases/{case_id}/notes")
async def add_note(case_id: str, body: NoteIn, user=Depends(get_current_user)):
    require_perm(user, "cases", "write")
    note = {
        "id": str(uuid.uuid4()), "case_id": case_id, "body": body.body,
        "visibility": body.visibility, "by": user.get("email"),
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    await db.case_notes.insert_one(note)
    return {k: v for k, v in note.items() if k != "_id"}


class WatchIn(BaseModel):
    entity_type: str  # district | sro | case | kpi
    entity_id: str
    threshold: float | None = None


@gov_router.post("/watches")
async def add_watch(body: WatchIn, user=Depends(get_current_user)):
    doc = {"id": str(uuid.uuid4()), **body.model_dump(), "user_email": user.get("email"),
           "ts": datetime.now(timezone.utc).isoformat()}
    await db.watches.insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


@gov_router.get("/watches")
async def list_watches(user=Depends(get_current_user)):
    return {"watches": await db.watches.find({"user_email": user.get("email")}, {"_id": 0}).to_list(100)}


class ThresholdIn(BaseModel):
    metric: str
    warn: float
    crit: float


@gov_router.post("/alert-thresholds")
async def set_threshold(body: ThresholdIn, user=Depends(get_current_user)):
    doc = {**body.model_dump(), "user_email": user.get("email")}
    await db.alert_thresholds.update_one(
        {"user_email": user.get("email"), "metric": body.metric}, {"$set": doc}, upsert=True)
    return doc


class HandoverIn(BaseModel):
    from_email: EmailStr
    to_email: EmailStr
    case_ids: list[str] = []


@gov_router.post("/handover")
async def handover(body: HandoverIn, user=Depends(get_current_user)):
    require_perm(user, "cases", "assign")
    n = 0
    for cid in body.case_ids:
        r = await db.cases.update_one({"id": cid}, {"$set": {
            "assignee": body.to_email.lower(),
            "handover_from": body.from_email.lower(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }})
        n += r.modified_count
    await notify(user_email=body.to_email.lower(), title="Case handover",
                 body=f"{n} cases reassigned to you", channels=["in_app", "email"])
    return {"reassigned": n}


class ReminderIn(BaseModel):
    case_id: str
    remind_at: str
    note: str | None = None


@gov_router.post("/reminders")
async def reminder(body: ReminderIn, user=Depends(get_current_user)):
    doc = {"id": str(uuid.uuid4()), **body.model_dump(), "user_email": user.get("email"),
           "status": "scheduled"}
    await db.reminders.insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


@gov_router.get("/calendar.ics")
async def calendar_ics(user=Depends(get_current_user)):
    rems = await db.reminders.find({"user_email": user.get("email")}, {"_id": 0}).to_list(50)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//MAHA-NONDANI//EN"]
    for r in rems:
        lines += [
            "BEGIN:VEVENT",
            f"UID:{r['id']}@maha-nondani",
            f"DTSTART:{r.get('remind_at','20260101T090000Z').replace('-','').replace(':','')[:15]}Z",
            f"SUMMARY:Reminder {r.get('case_id')}",
            f"DESCRIPTION:{r.get('note') or ''}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return {"ics": "\n".join(lines), "events": len(rems)}


class SavedView(BaseModel):
    name: str
    module: str
    filters: dict = {}
    shared: bool = True


@gov_router.post("/saved-views")
async def save_view(body: SavedView, user=Depends(get_current_user)):
    doc = {"id": str(uuid.uuid4()), **body.model_dump(), "owner": user.get("email")}
    await db.saved_views.insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


@gov_router.get("/saved-views")
async def list_views(user=Depends(get_current_user)):
    rows = await db.saved_views.find(
        {"$or": [{"owner": user.get("email")}, {"shared": True}]}, {"_id": 0}).to_list(100)
    return {"views": rows}


class AnnotationIn(BaseModel):
    target: str
    text: str
    x: float | None = None
    y: float | None = None


@gov_router.post("/annotations")
async def annotate(body: AnnotationIn, user=Depends(get_current_user)):
    doc = {"id": str(uuid.uuid4()), **body.model_dump(), "by": user.get("email"),
           "ts": datetime.now(timezone.utc).isoformat()}
    await db.annotations.insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


class BroadcastIn(BaseModel):
    title: str
    body: str
    audience: str = "all"


@gov_router.post("/broadcast")
async def broadcast(body: BroadcastIn, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    doc = {"id": str(uuid.uuid4()), **body.model_dump(), "by": user.get("email"),
           "ts": datetime.now(timezone.utc).isoformat()}
    await db.broadcasts.insert_one(doc)
    for email in ["admin@maha-nondani.gov.in", "dig@maha-nondani.gov.in", "jdr@maha-nondani.gov.in", "sro@maha-nondani.gov.in"]:
        await notify(user_email=email, title=body.title, body=body.body, channels=["in_app", "email"])
    return {k: v for k, v in doc.items() if k != "_id"}


@gov_router.get("/activity/{district}")
async def activity_feed(district: str, user=Depends(get_current_user)):
    events = await db.audit_events.find(
        {"meta.district": district}, {"_id": 0}).sort("ts", -1).to_list(50)
    if not events:
        events = [
            {"ts": datetime.now(timezone.utc).isoformat(), "action": "view", "resource": "executive",
             "actor": user.get("email"), "meta": {"district": district}},
        ]
    return {"district": district, "feed": events}


@gov_router.post("/eoffice/stub")
async def eoffice_stub(file_no: str = "IGR/2026/001", user=Depends(get_current_user)):
    doc = {
        "id": str(uuid.uuid4()), "file_no": file_no, "status": "movement_logged",
        "ts": datetime.now(timezone.utc).isoformat(), "by": user.get("email"),
        "mode": "sandbox",
    }
    await db.eoffice_events.insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


@gov_router.get("/presentation-mode")
async def presentation_mode(user=Depends(get_current_user)):
    return {
        "kiosk": True,
        "refresh_seconds": 60,
        "layout": "tv-wall",
        "hide_chrome": True,
        "url_hint": "/?kiosk=1",
    }


class LegalHoldIn(BaseModel):
    resource: str
    resource_id: str
    hold: bool = True


@gov_router.post("/legal-hold")
async def legal_hold(body: LegalHoldIn, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    doc = {**body.model_dump(), "by": user.get("email"), "ts": datetime.now(timezone.utc).isoformat()}
    await db.legal_holds.update_one(
        {"resource": body.resource, "resource_id": body.resource_id}, {"$set": doc}, upsert=True)
    return doc
