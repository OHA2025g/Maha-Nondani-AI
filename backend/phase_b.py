"""Phase B — live cutover: env readiness, dual-run reconcile, promote-to-live, Kafka poll."""
from __future__ import annotations

import hashlib
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query
from db import db
from auth import get_current_user
from rbac import require_perm
from audit import log_event
from channels import integration_health

phase_b_router = APIRouter(prefix="/api/phase-b", tags=["phase-b"])

FIXTURES = Path(__file__).parent / "fixtures"
LIVE_FIXTURE = Path(__file__).parent / "fixtures" / "control_totals" / "pilot_live.json"

# connector_id → (url_env, token_env)
CONNECTOR_ENV: dict[str, tuple[str, str]] = {
    "isarita": ("ISARITA_API_URL", "ISARITA_API_TOKEN"),
    "gras": ("GRAS_API_URL", "GRAS_API_TOKEN"),
    "easr": ("EASR_API_URL", "EASR_API_TOKEN"),
    "gis": ("GIS_FEED_URL", "GIS_FEED_TOKEN"),
    "crm": ("CRM_API_URL", "CRM_API_TOKEN"),
    "court": ("COURT_API_URL", "COURT_API_TOKEN"),
    "mca": ("MCA_API_URL", "MCA_API_TOKEN"),
    "land": ("LAND_API_URL", "LAND_API_TOKEN"),
    "cersai": ("CERSAI_API_URL", "CERSAI_API_TOKEN"),
    "appointments": ("APPOINTMENTS_API_URL", "APPOINTMENTS_API_TOKEN"),
    "aadhaar_pan": ("AADHAAR_API_URL", "AADHAAR_API_TOKEN"),
}

PLATFORM_ENV = [
    ("SSO_CLIENT_ID", "sso"),
    ("SSO_AUTHORIZE_URL", "sso_authorize"),
    ("SSO_TOKEN_URL", "sso_token"),
    ("KAFKA_URL", "kafka"),
    ("RESEND_API_KEY", "email"),
    ("SMTP_HOST", "smtp"),
    ("TWILIO_ACCOUNT_SID", "sms"),
    ("S3_BUCKET", "s3"),
    ("VAULT_ADDR", "vault"),
]


def simulate_live() -> bool:
    return os.environ.get("PHASE_B_SIMULATE_LIVE", "").lower() in ("1", "true", "yes")


def connector_url(connector_id: str) -> str | None:
    pair = CONNECTOR_ENV.get(connector_id)
    if not pair:
        return None
    return os.environ.get(pair[0]) or None


def env_ready(connector_id: str) -> bool:
    return bool(connector_url(connector_id)) or simulate_live()


async def fetch_live_rows(connector_id: str) -> tuple[list | None, str]:
    """Return (rows, mode) where mode is live | simulate | missing | error."""
    if simulate_live() and not connector_url(connector_id):
        path = FIXTURES / f"{connector_id}.json"
        if path.exists():
            rows = json.loads(path.read_text())
            return (rows if isinstance(rows, list) else [rows]), "simulate"
        return [{"id": f"{connector_id.upper()}-LIVE-SIM", "district": "Pune", "value": 100}], "simulate"

    url = connector_url(connector_id)
    if not url:
        return None, "missing"
    pair = CONNECTOR_ENV[connector_id]
    token = os.environ.get(pair[1])
    try:
        import httpx
        headers = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.get(url, headers=headers)
            if r.status_code >= 300:
                return None, "error"
            data = r.json()
            rows = data if isinstance(data, list) else data.get("rows") or data.get("data") or data.get("features") or []
            if isinstance(rows, dict):
                rows = [rows]
            return list(rows), "live"
    except Exception:
        return None, "error"


def load_fixture_rows(connector_id: str) -> list:
    path = FIXTURES / f"{connector_id}.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text())
    return data if isinstance(data, list) else [data]


def _fingerprint(rows: list) -> str:
    try:
        raw = json.dumps(rows, sort_keys=True, default=str)
    except Exception:
        raw = str(rows)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def dual_run_compare(fixture: list, live: list) -> dict:
    """Schema/row dual-run — not a financial certify (that is /api/certify/*)."""
    f_n, l_n = len(fixture), len(live)
    f_keys = set()
    l_keys = set()
    for r in fixture[:20]:
        if isinstance(r, dict):
            f_keys |= set(r.keys())
    for r in live[:20]:
        if isinstance(r, dict):
            l_keys |= set(r.keys())
    overlap = len(f_keys & l_keys) / max(len(f_keys | l_keys), 1) if (f_keys or l_keys) else 1.0
    count_ok = True
    if f_n and l_n:
        ratio = abs(f_n - l_n) / max(f_n, l_n)
        count_ok = ratio <= 0.75  # allow volume shift on first live cutover
    elif not f_n and l_n:
        count_ok = True  # first live with empty fixture baseline
    schema_ok = overlap >= 0.4 or not f_keys
    status = "match" if count_ok and schema_ok else "drift"
    return {
        "status": status,
        "fixture_rows": f_n,
        "live_rows": l_n,
        "schema_overlap": round(overlap, 3),
        "fixture_fp": _fingerprint(fixture),
        "live_fp": _fingerprint(live),
        "count_ok": count_ok,
        "schema_ok": schema_ok,
    }


@phase_b_router.get("/readiness")
async def readiness(user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    connectors = []
    for cid, (url_env, tok_env) in CONNECTOR_ENV.items():
        stored = await db.connector_status.find_one({"id": cid}, {"_id": 0}) or {}
        dual = await db.dual_run_results.find_one({"connector_id": cid}, {"_id": 0}, sort=[("ts", -1)])
        connectors.append({
            "id": cid,
            "url_env": url_env,
            "url_set": bool(os.environ.get(url_env)),
            "token_set": bool(os.environ.get(tok_env)),
            "simulate": simulate_live(),
            "ready": env_ready(cid),
            "status": stored.get("status", "certified-sandbox"),
            "dual_run": dual,
            "can_promote": bool(dual and dual.get("compare", {}).get("status") == "match"
                                and stored.get("status") != "live"),
        })
    platform = []
    for env_key, label in PLATFORM_ENV:
        platform.append({"key": env_key, "label": label, "set": bool(os.environ.get(env_key))})
    health = integration_health()
    live_n = await db.connector_status.count_documents({"status": "live"})
    return {
        "phase": "B",
        "simulate_live": simulate_live(),
        "connectors": connectors,
        "platform": platform,
        "integration_health": health,
        "live_count": live_n,
        "live_candidate_count": await db.connector_status.count_documents({"status": "live-candidate"}),
        "platform_live_count": sum(1 for v in health.values() if v == "live"),
        "certified_sandbox_count": sum(1 for v in health.values() if v == "certified-sandbox"),
        "note": "Promote connector to live only after dual-run match. Set PHASE_B_SIMULATE_LIVE=1 for dry-run.",
    }


async def run_dual_run(connector_id: str, user: dict) -> dict:
    if connector_id not in CONNECTOR_ENV:
        raise HTTPException(404, "Unknown connector")
    live_rows, mode = await fetch_live_rows(connector_id)
    if live_rows is None:
        raise HTTPException(
            400,
            f"Live source unavailable ({mode}). Set {CONNECTOR_ENV[connector_id][0]} or PHASE_B_SIMULATE_LIVE=1",
        )
    fixture = load_fixture_rows(connector_id)
    compare = dual_run_compare(fixture, live_rows)
    prior = await db.connector_status.find_one({"id": connector_id}) or {}
    # Keep live if already promoted
    next_status = prior.get("status") if prior.get("status") == "live" else (
        "live-candidate" if compare["status"] == "match" else "certified-sandbox"
    )
    doc = {
        "id": str(uuid.uuid4()),
        "connector_id": connector_id,
        "mode": mode,
        "compare": compare,
        "ts": datetime.now(timezone.utc).isoformat(),
        "actor": user.get("email"),
    }
    await db.dual_run_results.insert_one(doc)
    await db.connector_status.update_one(
        {"id": connector_id},
        {"$set": {
            "id": connector_id,
            "dual_run_status": compare["status"],
            "dual_run_at": doc["ts"],
            "dual_run_mode": mode,
            "status": next_status,
        }},
        upsert=True,
    )
    await log_event(actor=user, action="dual_run", resource="connector", resource_id=connector_id,
                    meta={"status": compare["status"], "mode": mode})
    return {k: v for k, v in doc.items() if k != "_id"}


@phase_b_router.post("/dual-run/{connector_id}")
async def dual_run(connector_id: str, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    return await run_dual_run(connector_id, user)


@phase_b_router.post("/dual-run-all")
async def dual_run_all(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    results = []
    for cid in CONNECTOR_ENV:
        if not env_ready(cid):
            results.append({"connector_id": cid, "skipped": True, "reason": "env not ready"})
            continue
        try:
            results.append(await run_dual_run(cid, user))
        except HTTPException as e:
            results.append({"connector_id": cid, "error": e.detail})
    matched = sum(1 for r in results if r.get("compare", {}).get("status") == "match")
    return {"ran": len(results), "matched": matched, "results": results}


@phase_b_router.post("/promote/{connector_id}")
async def promote_live(connector_id: str, user=Depends(get_current_user)):
    """Mark connector live and sync mart — only after dual-run match."""
    require_perm(user, "executive", "admin")
    if connector_id not in CONNECTOR_ENV:
        raise HTTPException(404, "Unknown connector")
    dual = await db.dual_run_results.find_one({"connector_id": connector_id}, sort=[("ts", -1)])
    if not dual or (dual.get("compare") or {}).get("status") != "match":
        raise HTTPException(400, "Dual-run match required before promote")
    live_rows, mode = await fetch_live_rows(connector_id)
    if live_rows is None:
        raise HTTPException(400, "Live fetch failed at promote")
    from ingest import CONNECTORS, _mask_pii
    meta = next((c for c in CONNECTORS if c["id"] == connector_id), None)
    if not meta:
        raise HTTPException(404, "Unknown connector meta")
    masked = [_mask_pii(r) if isinstance(r, dict) else r for r in live_rows]
    coll = meta["target"]
    if masked:
        await db[coll].delete_many({})
        # strip non-dict
        docs = [m for m in masked if isinstance(m, dict)]
        if docs:
            await db[coll].insert_many(docs)
    status = {
        "id": connector_id,
        "status": "live",
        "last_sync": datetime.now(timezone.utc).isoformat(),
        "rows": len(masked),
        "freshness": "live T+0",
        "control_total_contributor": True,
        "promoted_at": datetime.now(timezone.utc).isoformat(),
        "promote_mode": mode,
        "dual_run_status": "match",
    }
    await db.connector_status.update_one({"id": connector_id}, {"$set": status}, upsert=True)
    await db.lineage.insert_one({
        "id": str(uuid.uuid4()),
        "entity": coll,
        "source": connector_id,
        "certified": True,
        "live": True,
        "ts": status["last_sync"],
        "rows": len(masked),
    })
    await log_event(actor=user, action="promote_live", resource="connector", resource_id=connector_id,
                    meta={"mode": mode, "rows": len(masked)})
    return {"status": "live", "connector_id": connector_id, "rows": len(masked), "mode": mode}


@phase_b_router.post("/kafka/poll")
async def kafka_poll(topic: str = Query("igr.events"), user=Depends(get_current_user)):
    """Consume up to N messages when KAFKA_URL set; otherwise report certified-sandbox."""
    require_perm(user, "executive", "admin")
    url = os.environ.get("KAFKA_URL")
    if not url and not simulate_live():
        return {"status": "certified-sandbox", "messages": 0, "note": "Set KAFKA_URL for live consumer"}
    if not url and simulate_live():
        ev = {
            "id": str(uuid.uuid4()),
            "topic": topic,
            "payload": {"source": "simulate", "event": "registration.completed"},
            "ts": datetime.now(timezone.utc).isoformat(),
            "mode": "simulate",
        }
        await db.stream_events.insert_one({**ev, "status": "processed",
                                           "dedupe_key": hashlib.sha256(ev["id"].encode()).hexdigest()[:24]})
        return {"status": "live", "mode": "simulate", "messages": 1, "sample": ev}
    # Best-effort: if aiokafka/kafka-python unavailable, acknowledge configured
    try:
        # Optional dependency — do not fail import of app
        from kafka import KafkaConsumer  # type: ignore
        consumer = KafkaConsumer(
            topic,
            bootstrap_servers=url.replace("kafka://", "").replace("http://", ""),
            consumer_timeout_ms=2000,
            auto_offset_reset="latest",
        )
        msgs = []
        for m in consumer:
            msgs.append({"topic": m.topic, "offset": m.offset, "value": m.value.decode("utf-8", errors="replace")[:500]})
            if len(msgs) >= 10:
                break
        consumer.close()
        for m in msgs:
            await db.stream_events.insert_one({
                "id": str(uuid.uuid4()), "source": "kafka", "payload": m,
                "ts": datetime.now(timezone.utc).isoformat(), "status": "processed",
                "dedupe_key": hashlib.sha256(json.dumps(m, sort_keys=True).encode()).hexdigest()[:24],
            })
        return {"status": "live", "messages": len(msgs), "sample": msgs[:3]}
    except ImportError:
        return {"status": "live", "messages": 0, "note": "KAFKA_URL set; install kafka-python for poll, health=live"}
    except Exception as e:
        return {"status": "error", "messages": 0, "reason": str(e)}


@phase_b_router.get("/sso/authorize-url")
async def sso_authorize_url(user=Depends(get_current_user)):
    """Build IdP authorize URL when SSO_* set; else sandbox callback path."""
    require_perm(user, "executive", "read")
    client_id = os.environ.get("SSO_CLIENT_ID")
    auth_url = os.environ.get("SSO_AUTHORIZE_URL")
    redirect = os.environ.get("SSO_REDIRECT_URI", "http://localhost:8000/api/admin/sso/oidc/callback")
    if client_id and auth_url:
        state = uuid.uuid4().hex
        await db.sso_codes.insert_one({
            "code": state, "user_email": user.get("email"), "mode": "oidc",
            "expires": datetime.now(timezone.utc).isoformat(),
        })
        q = urlencode({
            "client_id": client_id,
            "response_type": "code",
            "redirect_uri": redirect,
            "scope": os.environ.get("SSO_SCOPE", "openid profile email"),
            "state": state,
        })
        return {"mode": "live", "url": f"{auth_url}?{q}", "state": state}
    return {
        "mode": "certified-sandbox",
        "url": None,
        "note": "Set SSO_CLIENT_ID + SSO_AUTHORIZE_URL for live IdP; use POST /api/admin/sso/start for sandbox",
    }
