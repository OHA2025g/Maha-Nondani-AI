"""CSV import wizard + sandbox connectors + MDM + catalog + validation."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from db import db
from auth import get_current_user
from rbac import require_perm
from audit import log_event
from metrics import METRIC_CATALOG

ingest_router = APIRouter(prefix="/api/ingest", tags=["ingest"])

FIXTURES = Path(__file__).parent / "fixtures"

CONNECTORS = [
    {"id": "isarita", "name": "i-SARITA Registration", "status": "certified-sandbox", "refresh": "Near real-time", "target": "registration_feed"},
    {"id": "gras", "name": "GRAS / Treasury Payments", "status": "certified-sandbox", "refresh": "Daily", "target": "payment_feed"},
    {"id": "easr", "name": "e-ASR / Valuation", "status": "certified-sandbox", "refresh": "Daily", "target": "asr_feed"},
    {"id": "gis", "name": "GIS / Cadastral", "status": "certified-sandbox", "refresh": "Weekly", "target": "gis_feed"},
    {"id": "crm", "name": "CRM / Grievances", "status": "certified-sandbox", "refresh": "Daily", "target": "crm_feed"},
    {"id": "court", "name": "Court / Adjudication", "status": "certified-sandbox", "refresh": "Daily", "target": "court_feed"},
    {"id": "mca", "name": "MCA Company Registry", "status": "certified-sandbox", "refresh": "Weekly", "target": "mca_feed"},
    {"id": "land", "name": "Land records 7/12", "status": "certified-sandbox", "refresh": "Weekly", "target": "land_feed"},
    {"id": "cersai", "name": "CERSAI encumbrance", "status": "certified-sandbox", "refresh": "Weekly", "target": "cersai_feed"},
    {"id": "appointments", "name": "Appointment booking", "status": "certified-sandbox", "refresh": "Near real-time", "target": "appointment_feed"},
    {"id": "aadhaar_pan", "name": "Aadhaar/PAN resolution", "status": "certified-sandbox", "refresh": "On demand", "target": "entity_resolution"},
]

PII_KEYS = {"aadhaar", "pan", "phone", "mobile", "email", "citizen_name", "applicant"}


def _mask_pii(row: dict) -> dict:
    out = {}
    for k, v in row.items():
        if k.lower() in PII_KEYS or any(p in k.lower() for p in ("aadhaar", "pan", "phone")):
            s = str(v)
            out[k] = (s[:2] + "***" + s[-2:]) if len(s) > 4 else "***"
        else:
            out[k] = v
    return out


class ImportConfirm(BaseModel):
    preview_id: str
    mapping: dict[str, str]
    target: str = "districts"


class ValidationRule(BaseModel):
    id: str | None = None
    field: str
    rule: str  # required | numeric | regex
    pattern: str | None = None
    active: bool = True


class WebhookIn(BaseModel):
    url: str
    events: list[str] = ["case.created"]
    active: bool = True


@ingest_router.get("/connectors")
async def list_connectors(user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    stored = {c["id"]: c for c in await db.connector_status.find({}, {"_id": 0}).to_list(50)}
    out = []
    for c in CONNECTORS:
        s = stored.get(c["id"], {})
        out.append({**c, **s})
    return {"connectors": out}


async def _fetch_live_connector(connector_id: str) -> list | None:
    """Phase B: pull via phase_b env map (GIS_FEED_URL etc.)."""
    from phase_b import fetch_live_rows
    rows, mode = await fetch_live_rows(connector_id)
    if mode in ("missing", "error") or rows is None:
        return None
    return rows


@ingest_router.post("/connectors/{connector_id}/sync")
async def sync_connector(connector_id: str, user=Depends(get_current_user)):
    """Sync fixture (default) or live extract. Status is live only after Phase B promote."""
    require_perm(user, "executive", "admin")
    meta = next((c for c in CONNECTORS if c["id"] == connector_id), None)
    if not meta:
        raise HTTPException(404, "Unknown connector")
    prior = await db.connector_status.find_one({"id": connector_id}) or {}
    promoted = prior.get("status") == "live"
    from phase_b import env_ready, fetch_live_rows
    rows = None
    source_mode = "fixture"
    if promoted or env_ready(connector_id):
        fetched, mode = await fetch_live_rows(connector_id)
        if fetched is not None:
            rows, source_mode = fetched, mode
    if rows is None:
        FIXTURES.mkdir(exist_ok=True)
        path = FIXTURES / f"{connector_id}.json"
        if not path.exists():
            sample = [{"id": f"{connector_id.upper()}-1", "district": "Pune", "value": 100,
                       "ts": datetime.now(timezone.utc).isoformat()}]
            path.write_text(json.dumps(sample, indent=2))
        rows = json.loads(path.read_text())
        source_mode = "fixture"
    masked = [_mask_pii(r) for r in rows if isinstance(r, dict)]
    coll = meta["target"]
    if masked:
        await db[coll].delete_many({})
        await db[coll].insert_many(masked)
    if promoted:
        st = "live"
    elif prior.get("dual_run_status") == "match":
        st = "live-candidate"
    else:
        st = "certified-sandbox"
    status = {
        "id": connector_id,
        "status": st,
        "last_sync": datetime.now(timezone.utc).isoformat(),
        "rows": len(masked),
        "freshness": "live T+0" if st == "live" else "certified-sandbox T+0",
        "control_total_contributor": True,
        "source_mode": source_mode,
        "http_requests": len(masked),
        "http_5xx": sum(1 for r in masked if str(r.get("http_status") or r.get("status") or "").startswith("5")),
    }
    for k in ("dual_run_status", "dual_run_at", "dual_run_mode", "promoted_at"):
        if prior.get(k):
            status[k] = prior[k]
    await db.connector_status.update_one({"id": connector_id}, {"$set": status}, upsert=True)
    await db.lineage.insert_one({
        "id": str(uuid.uuid4()),
        "entity": coll,
        "source": connector_id,
        "certified": True,
        "live": st == "live",
        "ts": status["last_sync"],
        "rows": len(masked),
    })
    await log_event(actor=user, action="sync", resource="connector", resource_id=connector_id,
                    meta={"rows": len(masked), "status": st, "source_mode": source_mode})
    return {
        "status": status["status"], "rows": len(masked), "collection": coll, "source_mode": source_mode,
        "hint": "POST /api/phase-b/dual-run/{id} then /promote/{id} for live",
    }


@ingest_router.get("/data-quality")
async def data_quality(user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    counts = {
        "districts": await db.districts.count_documents({}),
        "sros": await db.sros.count_documents({}),
        "risk_cases": await db.risk_cases.count_documents({}),
        "refund_cases": await db.refund_cases.count_documents({}),
        "asr_zones": await db.asr_zones.count_documents({}),
    }
    connectors = await db.connector_status.find({}, {"_id": 0}).to_list(50)
    return {
        "as_of": datetime.now(timezone.utc).isoformat(),
        "completeness": {k: min(100, v) for k, v in counts.items()},
        "freshness_hours": {k: 6 for k in counts},
        "connectors_live": len([c for c in connectors if c.get("status") in ("sandbox-live", "certified-sandbox", "live")]),
        "issues": [
            {"severity": "Low", "message": "External systems simulated via sandbox fixtures"},
        ],
        "lineage": await db.lineage.find({}, {"_id": 0}).sort("ts", -1).to_list(20),
    }


@ingest_router.post("/etl/run")
async def etl_run(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    job = {
        "id": str(uuid.uuid4()),
        "ts": datetime.now(timezone.utc).isoformat(),
        "status": "ok",
        "retries": 0,
        "steps": [],
    }
    for c in CONNECTORS[:4]:
        try:
            r = await sync_connector(c["id"], user)
            job["steps"].append({"connector": c["id"], "ok": True, "rows": r["rows"]})
        except Exception as e:
            job["steps"].append({"connector": c["id"], "ok": False, "error": str(e)})
            job["retries"] += 1
    await db.etl_jobs.insert_one(job)
    return {k: v for k, v in job.items() if k != "_id"}


@ingest_router.post("/csv/preview")
async def csv_preview(file: UploadFile = File(...), user=Depends(get_current_user)):
    if user.get("role") == "IGR-HQ":
        require_perm(user, "executive", "admin")
    else:
        require_perm(user, "executive", "export")
    raw = (await file.read()).decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(raw))
    rows = []
    for i, row in enumerate(reader):
        if i >= 50:
            break
        rows.append(row)
    preview_id = str(uuid.uuid4())
    await db.import_previews.insert_one({
        "id": preview_id,
        "filename": file.filename,
        "columns": reader.fieldnames or [],
        "sample": rows,
        "all_rows": rows,
        "created_by": user.get("email"),
        "ts": datetime.now(timezone.utc).isoformat(),
    })
    await log_event(actor=user, action="import_preview", resource="csv", meta={"filename": file.filename})
    return {"preview_id": preview_id, "columns": reader.fieldnames or [], "sample": rows[:20], "row_estimate": len(rows)}


@ingest_router.post("/csv/confirm")
async def csv_confirm(body: ImportConfirm, user=Depends(get_current_user)):
    if user.get("role") != "IGR-HQ":
        require_perm(user, "executive", "export")
    else:
        require_perm(user, "executive", "admin")
    prev = await db.import_previews.find_one({"id": body.preview_id})
    if not prev:
        raise HTTPException(404, "Preview not found")
    rules = await db.validation_rules.find({"active": True}, {"_id": 0}).to_list(100)
    written = 0
    errors = []
    for raw in prev.get("all_rows") or prev.get("sample") or []:
        mapped = {}
        for src, dst in body.mapping.items():
            if src in raw:
                mapped[dst] = raw[src]
        for rule in rules:
            val = mapped.get(rule["field"])
            if rule["rule"] == "required" and (val is None or val == ""):
                errors.append({"row": mapped, "error": f"{rule['field']} required"})
                continue
            if rule["rule"] == "numeric" and val not in (None, ""):
                try:
                    float(val)
                except Exception:
                    errors.append({"row": mapped, "error": f"{rule['field']} not numeric"})
                    continue
            if rule["rule"] == "regex" and rule.get("pattern") and val:
                if not re.match(rule["pattern"], str(val)):
                    errors.append({"row": mapped, "error": f"{rule['field']} regex fail"})
                    continue
        mapped = _mask_pii(mapped)
        if body.target == "districts" and mapped.get("name"):
            await db.districts.update_one({"name": mapped["name"]}, {"$set": mapped}, upsert=True)
            written += 1
        else:
            await db[body.target].insert_one({**mapped, "import_id": body.preview_id})
            written += 1
    await log_event(actor=user, action="import_confirm", resource=body.target, meta={"written": written, "errors": len(errors)})
    return {"status": "written", "written": written, "errors": errors[:20], "mapping": body.mapping}


@ingest_router.get("/mdm/districts")
async def mdm_districts(user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    return {"districts": await db.districts.find({}, {"_id": 0, "name": 1, "division": 1, "code": 1}).to_list(200)}


@ingest_router.get("/mdm/articles")
async def mdm_articles(user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    articles = await db.articles.find({}, {"_id": 0}).to_list(100)
    if not articles:
        articles = [
            {"code": "SALE", "name": "Sale Deed", "duty_rate": 5},
            {"code": "GIFT", "name": "Gift", "duty_rate": 3},
            {"code": "LEASE", "name": "Lease", "duty_rate": 2},
            {"code": "MORT", "name": "Mortgage", "duty_rate": 0.5},
        ]
        await db.articles.insert_many(articles)
    return {"articles": articles}


@ingest_router.get("/reference/versions")
async def ref_versions(user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    return {
        "asr_years": [{"year": 2024, "status": "active"}, {"year": 2025, "status": "draft"}],
        "duty_rates": [{"article": "SALE", "rate": 5, "version": "v2025"}],
    }


@ingest_router.get("/catalog")
async def data_catalog(user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    fields = [
        {"collection": "districts", "field": "revenue_cr", "type": "number", "pii": False},
        {"collection": "risk_cases", "field": "exposure_lakh", "type": "number", "pii": False},
        {"collection": "refund_cases", "field": "amount_lakh", "type": "number", "pii": False},
    ]
    metrics = list(METRIC_CATALOG.values())
    return {"fields": fields, "metrics": metrics}


@ingest_router.get("/sandbox/anonymised")
async def anonymised(user=Depends(get_current_user)):
    require_perm(user, "executive", "export")
    districts = await db.districts.find({}, {"_id": 0, "name": 1, "division": 1, "revenue_cr": 1, "registrations": 1}).to_list(50)
    for d in districts:
        d["name"] = f"District-{hash(d['name']) % 1000}"
    return {"dataset": "anonymised_analytics_sandbox", "rows": districts}


@ingest_router.get("/validation-rules")
async def list_rules(user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    return {"rules": await db.validation_rules.find({}, {"_id": 0}).to_list(100)}


@ingest_router.post("/validation-rules")
async def upsert_rule(body: ValidationRule, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    doc = body.model_dump()
    doc["id"] = doc.get("id") or str(uuid.uuid4())
    await db.validation_rules.update_one({"id": doc["id"]}, {"$set": doc}, upsert=True)
    return doc


@ingest_router.get("/webhooks")
async def list_webhooks(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    return {"webhooks": await db.webhooks.find({}, {"_id": 0}).to_list(50)}


@ingest_router.post("/webhooks")
async def create_webhook(body: WebhookIn, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    doc = {"id": str(uuid.uuid4()), **body.model_dump()}
    await db.webhooks.insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


@ingest_router.post("/synthetic/generate")
async def synth(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    from seed import seed_all
    await seed_all(force=False)
    await log_event(actor=user, action="synthetic_generate", resource="seed")
    return {"status": "ok", "message": "Synthetic demo data ensured via seed"}
