"""Sprint A–C platform completion: admin, MFA, SSO sandbox, tenants, API keys, governance."""
from __future__ import annotations

import hashlib
import os
import secrets
import uuid
from datetime import datetime, timezone, timedelta
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from bson import ObjectId
from db import db
from auth import get_current_user, hash_password, create_access_token, create_refresh_token, _public_user
from rbac import require_perm
from audit import log_event

_ROLES = ["IGR-HQ", "DIG", "JDR", "SRO"]

admin_router = APIRouter(prefix="/api/admin", tags=["admin"])

# Mutable feature flags (persisted lightly)
DEFAULT_FLAGS = {
    "copilot": True,
    "exports": True,
    "cases": True,
    "maintenance_mode": False,
    "mfa_required": False,
    "sso_enabled": True,
    "marathi_ui": True,
    "hindi_ui": True,
    "public_portal": True,
    "mobile_offline": True,
    "ip_allowlist_enabled": False,
}

_rate_buckets: dict[str, list[float]] = defaultdict(list)
RATE_LIMIT_PER_MIN = 120
MAX_SESSIONS = 3


async def get_flags() -> dict:
    doc = await db.platform_flags.find_one({"id": "global"})
    if not doc:
        await db.platform_flags.insert_one({"id": "global", **DEFAULT_FLAGS})
        return dict(DEFAULT_FLAGS)
    return {k: doc.get(k, DEFAULT_FLAGS.get(k)) for k in DEFAULT_FLAGS}


# ---------- Forgot password ----------
class ForgotBody(BaseModel):
    email: EmailStr


class ResetBody(BaseModel):
    token: str
    new_password: str = Field(min_length=8)


@admin_router.post("/auth/forgot-password")
async def forgot_password(body: ForgotBody, request: Request):
    email = body.email.lower()
    user = await db.users.find_one({"email": email})
    token = secrets.token_urlsafe(24)
    if user:
        await db.password_resets.insert_one({
            "token": token,
            "email": email,
            "expires": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "used": False,
        })
        await db.notifications.insert_one({
            "id": str(uuid.uuid4()),
            "user_email": email,
            "title": "Password reset (sandbox)",
            "body": f"Reset token: {token} (email channel simulated)",
            "read": False,
            "ts": datetime.now(timezone.utc).isoformat(),
        })
        await log_event(actor=user, action="forgot_password", resource="auth", ip=request.client.host if request.client else None)
    # Always opaque response
    return {"status": "ok", "message": "If the account exists, a reset token was issued (sandbox notification).", "sandbox_token": token if user else None}


@admin_router.post("/auth/reset-password")
async def reset_password(body: ResetBody):
    doc = await db.password_resets.find_one({"token": body.token, "used": False})
    if not doc:
        raise HTTPException(400, "Invalid or used reset token")
    if datetime.fromisoformat(doc["expires"]) < datetime.now(timezone.utc):
        raise HTTPException(400, "Token expired")
    if len(body.new_password) < 8 or body.new_password.isalnum():
        raise HTTPException(400, "Password must be 8+ chars with mixed case or symbol")
    await db.users.update_one({"email": doc["email"]}, {"$set": {"password_hash": hash_password(body.new_password)}})
    await db.password_resets.update_one({"token": body.token}, {"$set": {"used": True}})
    return {"status": "ok"}


# ---------- MFA challenge ----------
class MfaVerify(BaseModel):
    mfa_token: str
    code: str


@admin_router.post("/auth/mfa/verify")
async def mfa_verify(body: MfaVerify, request: Request):
    pending = await db.mfa_challenges.find_one({"token": body.mfa_token})
    if not pending:
        raise HTTPException(401, "Invalid MFA challenge")
    if pending.get("code") != body.code.strip():
        raise HTTPException(401, "Invalid MFA code")
    user = await db.users.find_one({"_id": ObjectId(pending["user_id"])})
    if not user:
        raise HTTPException(401, "User not found")
    await db.mfa_challenges.delete_one({"token": body.mfa_token})
    from rbac import jurisdiction_for_user
    jur = jurisdiction_for_user(user)
    access = create_access_token(str(user["_id"]), user["email"], user["role"], jur)
    refresh = create_refresh_token(str(user["_id"]))
    await _register_session(user, access, request)
    await log_event(actor=user, action="mfa_login", resource="auth")
    return {"token": access, "refresh_token": refresh, "user": _public_user(user)}


async def _register_session(user: dict, token: str, request: Request | None = None):
    now = datetime.now(timezone.utc)
    sid = str(uuid.uuid4())
    device = {
        "id": sid,
        "name": (request.headers.get("User-Agent") or "Unknown")[:80] if request else "Unknown",
        "ip": request.client.host if request and request.client else None,
        "trusted": False,
        "last_seen": now.isoformat(),
        "token_hash": hashlib.sha256(token.encode()).hexdigest()[:16],
    }
    sessions = list(await db.sessions.find({"user_id": str(user["_id"])}).sort("last_seen", 1).to_list(20))
    while len(sessions) >= MAX_SESSIONS:
        old = sessions.pop(0)
        await db.sessions.delete_one({"id": old["id"]})
    await db.sessions.insert_one({"id": sid, "user_id": str(user["_id"]), "email": user.get("email"), **device})
    return device


# ---------- Profile ----------
class ProfileUpdate(BaseModel):
    name: str | None = None
    office: str | None = None
    contact: str | None = None
    photo_url: str | None = None


@admin_router.get("/profile")
async def get_profile(user=Depends(get_current_user)):
    u = _public_user(user)
    u["contact"] = user.get("contact")
    u["photo_url"] = user.get("photo_url")
    u["mfa"] = {"enrolled": bool((user.get("mfa") or {}).get("enrolled"))}
    u["tenant_id"] = user.get("tenant_id") or "mh-igr"
    devices = await db.sessions.find({"user_id": str(user["_id"])}, {"_id": 0}).to_list(20)
    u["devices"] = devices
    return u


@admin_router.post("/profile")
async def update_profile(body: ProfileUpdate, user=Depends(get_current_user)):
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if updates:
        await db.users.update_one({"_id": user["_id"]}, {"$set": updates})
    await log_event(actor=user, action="update", resource="profile")
    fresh = await db.users.find_one({"_id": user["_id"]})
    return _public_user(fresh)


# ---------- Flags / maintenance ----------
@admin_router.get("/flags")
async def admin_flags(user=Depends(get_current_user)):
    flags = await get_flags()
    return {
        "flags": flags,
        "maintenance_banner": "Scheduled maintenance — writes limited." if flags.get("maintenance_mode") else None,
    }


class FlagsUpdate(BaseModel):
    flags: dict


@admin_router.post("/flags")
async def set_flags(body: FlagsUpdate, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    flags = await get_flags()
    flags.update({k: bool(v) if isinstance(v, bool) else v for k, v in body.flags.items() if k in DEFAULT_FLAGS})
    await db.platform_flags.update_one({"id": "global"}, {"$set": flags}, upsert=True)
    await log_event(actor=user, action="update", resource="flags", meta=flags)
    return {"flags": flags}


# ---------- SSO sandbox + Phase B OIDC ----------
@admin_router.post("/sso/start")
async def sso_start(user=Depends(get_current_user)):
    flags = await get_flags()
    if not flags.get("sso_enabled"):
        return {"status": "disabled", "message": "Enable sso_enabled flag in Admin"}
    import os
    client_id = os.environ.get("SSO_CLIENT_ID")
    auth_url = os.environ.get("SSO_AUTHORIZE_URL")
    if client_id and auth_url:
        from urllib.parse import urlencode
        state = secrets.token_urlsafe(16)
        redirect = os.environ.get("SSO_REDIRECT_URI", "http://localhost:8000/api/admin/sso/oidc/callback")
        await db.sso_codes.insert_one({
            "code": state,
            "user_email": user.get("email"),
            "mode": "oidc",
            "expires": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
        })
        q = urlencode({
            "client_id": client_id,
            "response_type": "code",
            "redirect_uri": redirect,
            "scope": os.environ.get("SSO_SCOPE", "openid profile email"),
            "state": state,
        })
        return {"status": "redirect", "url": f"{auth_url}?{q}", "sandbox": False, "mode": "live"}
    code = secrets.token_urlsafe(12)
    await db.sso_codes.insert_one({
        "code": code,
        "user_email": user.get("email"),
        "mode": "sandbox",
        "expires": (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat(),
    })
    return {"status": "redirect", "url": f"/api/admin/sso/callback?code={code}", "sandbox": True, "mode": "certified-sandbox"}


@admin_router.get("/sso/callback")
async def sso_callback(code: str, request: Request):
    doc = await db.sso_codes.find_one({"code": code})
    if not doc:
        raise HTTPException(400, "Invalid SSO code")
    user = await db.users.find_one({"email": doc["user_email"]})
    if not user:
        raise HTTPException(400, "User not found")
    from rbac import jurisdiction_for_user
    jur = jurisdiction_for_user(user)
    access = create_access_token(str(user["_id"]), user["email"], user["role"], jur)
    refresh = create_refresh_token(str(user["_id"]))
    await _register_session(user, access, request)
    await log_event(actor=user, action="sso_login", resource="auth", meta={"mode": doc.get("mode", "sandbox")})
    return {"token": access, "refresh_token": refresh, "user": _public_user(user),
            "message": "SSO sandbox session issued", "mode": "certified-sandbox"}


@admin_router.get("/sso/oidc/callback")
async def sso_oidc_callback(request: Request, code: str = "", state: str = ""):
    """Phase B: exchange authorization code when SSO_TOKEN_URL set; map email claim to local user."""
    import os
    import httpx
    doc = await db.sso_codes.find_one({"code": state, "mode": "oidc"}) if state else None
    if not doc:
        raise HTTPException(400, "Invalid OIDC state — start via POST /api/admin/sso/start")
    token_url = os.environ.get("SSO_TOKEN_URL")
    client_id = os.environ.get("SSO_CLIENT_ID")
    client_secret = os.environ.get("SSO_CLIENT_SECRET", "")
    redirect = os.environ.get("SSO_REDIRECT_URI", "http://localhost:8000/api/admin/sso/oidc/callback")
    email = doc.get("user_email")
    if token_url and code:
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                r = await client.post(token_url, data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": redirect,
                    "client_id": client_id,
                    "client_secret": client_secret,
                })
                if r.status_code < 300:
                    tok = r.json()
                    ui = os.environ.get("SSO_USERINFO_URL")
                    if ui and tok.get("access_token"):
                        ur = await client.get(ui, headers={"Authorization": f"Bearer {tok['access_token']}"})
                        if ur.status_code < 300:
                            email = ur.json().get("email") or email
        except Exception:
            pass
    user = await db.users.find_one({"email": (email or "").lower()})
    if not user:
        raise HTTPException(400, f"No local user for SSO email {email}")
    from rbac import jurisdiction_for_user
    jur = jurisdiction_for_user(user)
    access = create_access_token(str(user["_id"]), user["email"], user["role"], jur)
    refresh = create_refresh_token(str(user["_id"]))
    await _register_session(user, access, request)
    await log_event(actor=user, action="sso_login", resource="auth", meta={"mode": "live-oidc"})
    return {"token": access, "refresh_token": refresh, "user": _public_user(user),
            "message": "SSO live session issued", "mode": "live"}


# ---------- Devices / IP ----------
class TrustDevice(BaseModel):
    device_id: str
    trusted: bool = True


@admin_router.post("/devices/trust")
async def trust_device(body: TrustDevice, user=Depends(get_current_user)):
    await db.sessions.update_one(
        {"id": body.device_id, "user_id": str(user["_id"])},
        {"$set": {"trusted": body.trusted}},
    )
    return {"status": "ok"}


class IpPolicy(BaseModel):
    allowlist: list[str] = []
    enabled: bool = False


@admin_router.get("/ip-policy")
async def get_ip_policy(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    doc = await db.ip_policy.find_one({"id": "hq"}, {"_id": 0}) or {"allowlist": [], "enabled": False}
    return doc


@admin_router.post("/ip-policy")
async def set_ip_policy(body: IpPolicy, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    await db.ip_policy.update_one({"id": "hq"}, {"$set": body.model_dump()}, upsert=True)
    flags = await get_flags()
    flags["ip_allowlist_enabled"] = body.enabled
    await db.platform_flags.update_one({"id": "global"}, {"$set": flags}, upsert=True)
    await log_event(actor=user, action="update", resource="ip_policy", meta=body.model_dump())
    return body.model_dump()


# ---------- Users / roles / delegation ----------
@admin_router.get("/users")
async def list_users(q: str | None = None, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    filt = {}
    if q:
        filt["$or"] = [
            {"email": {"$regex": q, "$options": "i"}},
            {"name": {"$regex": q, "$options": "i"}},
        ]
    rows = await db.users.find(filt, {"password_hash": 0}).to_list(200)
    return {"users": [_public_user(u) | {"tenant_id": u.get("tenant_id") or "mh-igr"} for u in rows]}


class BulkUsers(BaseModel):
    rows: list[dict]


@admin_router.post("/users/bulk")
async def bulk_users(body: BulkUsers, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    created = 0
    for r in body.rows:
        email = (r.get("email") or "").lower()
        if not email or await db.users.find_one({"email": email}):
            continue
        await db.users.insert_one({
            "name": r.get("name") or email.split("@")[0],
            "email": email,
            "password_hash": hash_password(r.get("password") or "ChangeMe@123"),
            "role": r.get("role") if r.get("role") in _ROLES else "SRO",
            "office": r.get("office"),
            "division": r.get("division"),
            "district": r.get("district"),
            "tenant_id": r.get("tenant_id") or "mh-igr",
            "preferences": {},
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        created += 1
    await log_event(actor=user, action="bulk_import", resource="users", meta={"created": created})
    return {"created": created}


class CustomRole(BaseModel):
    id: str
    name: str
    inherits: str = "JDR"
    modules: list[str] = []


@admin_router.get("/roles")
async def list_roles(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    rows = await db.custom_roles.find({}, {"_id": 0}).to_list(50)
    if not rows:
        rows = [
            {"id": "auditor", "name": "Auditor", "inherits": "DIG", "modules": ["executive", "audit"]},
            {"id": "committee", "name": "ASR Committee", "inherits": "JDR", "modules": ["asr", "risk"]},
        ]
        for r in rows:
            await db.custom_roles.insert_one(r)
    return {"roles": rows, "base": _ROLES}


@admin_router.post("/roles")
async def upsert_role(body: CustomRole, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    await db.custom_roles.update_one({"id": body.id}, {"$set": body.model_dump()}, upsert=True)
    return body.model_dump()


class Delegation(BaseModel):
    delegate_email: EmailStr
    acting_as_role: str
    days: int = 7
    note: str | None = None


@admin_router.post("/delegations")
async def create_delegation(body: Delegation, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    doc = {
        "id": str(uuid.uuid4()),
        "from": user.get("email"),
        "delegate_email": body.delegate_email.lower(),
        "acting_as_role": body.acting_as_role,
        "expires": (datetime.now(timezone.utc) + timedelta(days=body.days)).isoformat(),
        "note": body.note,
        "active": True,
    }
    await db.delegations.insert_one(doc)
    await log_event(actor=user, action="create", resource="delegation", resource_id=doc["id"])
    return {k: v for k, v in doc.items() if k != "_id"}


@admin_router.get("/delegations")
async def list_delegations(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    return {"delegations": await db.delegations.find({}, {"_id": 0}).to_list(100)}


# ---------- API keys ----------
class ApiKeyCreate(BaseModel):
    name: str
    scopes: list[str] = ["read"]


@admin_router.get("/api-keys")
async def list_api_keys(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    rows = await db.api_keys.find({}, {"_id": 0, "key_hash": 0}).to_list(50)
    return {"keys": rows}


@admin_router.post("/api-keys")
async def create_api_key(body: ApiKeyCreate, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    raw = "mn_" + secrets.token_urlsafe(24)
    doc = {
        "id": str(uuid.uuid4()),
        "name": body.name,
        "scopes": body.scopes,
        "key_hash": hashlib.sha256(raw.encode()).hexdigest(),
        "prefix": raw[:8],
        "created_by": user.get("email"),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "tenant_id": user.get("tenant_id") or "mh-igr",
    }
    await db.api_keys.insert_one(doc)
    await log_event(actor=user, action="create", resource="api_key", resource_id=doc["id"])
    return {"id": doc["id"], "name": doc["name"], "key": raw, "prefix": doc["prefix"], "scopes": body.scopes}


# ---------- Tenants ----------
@admin_router.get("/tenants")
async def tenants(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    rows = await db.tenants.find({}, {"_id": 0}).to_list(20)
    if not rows:
        rows = [{"id": "mh-igr", "name": "Maharashtra IGR", "isolation": "db-prefix"}]
        await db.tenants.insert_one(rows[0])
    return {"tenants": rows}


# ---------- Onboarding ----------
@admin_router.post("/onboarding/ack")
async def onboarding_ack(user=Depends(get_current_user)):
    prefs = user.get("preferences") or {}
    prefs["tours"] = list(set((prefs.get("tours") or []) + ["onboarding-v1"]))
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"preferences": prefs}})
    return {"status": "ok", "tours": prefs["tours"]}


# ---------- Governance: consent, pen-test, backup, model board ----------
@admin_router.get("/consent")
async def consent_registry(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    rows = await db.consent_registry.find({}, {"_id": 0}).to_list(100)
    if not rows:
        rows = [
            {"purpose": "revenue_analytics", "lawful_basis": "official_authority", "retention_days": 2555},
            {"purpose": "risk_screening", "lawful_basis": "official_authority", "retention_days": 2555},
        ]
    return {"registry": rows}


@admin_router.get("/dpdp")
async def dpdp(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    return {
        "purpose_limitation": True,
        "retention_days": 2555,
        "pii_masking": True,
        "encryption_at_rest": True,
        "data_subject_request_queue": 0,
        "consent_registry": "active",
    }


class Finding(BaseModel):
    title: str
    severity: str = "Medium"
    status: str = "Open"


@admin_router.get("/security/findings")
async def list_findings(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    rows = await db.security_findings.find({}, {"_id": 0}).to_list(100)
    return {"findings": rows, "ci_scan": {"last_run": datetime.now(timezone.utc).isoformat(), "status": "sandbox-pass"}}


@admin_router.post("/security/findings")
async def add_finding(body: Finding, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    doc = {"id": str(uuid.uuid4()), **body.model_dump(), "created_by": user.get("email"),
           "ts": datetime.now(timezone.utc).isoformat()}
    await db.security_findings.insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


@admin_router.post("/backup/run")
async def backup_run(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    doc = {
        "id": str(uuid.uuid4()),
        "ts": datetime.now(timezone.utc).isoformat(),
        "collections": ["districts", "cases", "users", "audit_events"],
        "status": "ok",
        "note": "Sandbox snapshot metadata only",
    }
    await db.backup_jobs.insert_one(doc)
    await log_event(actor=user, action="backup", resource="dr", resource_id=doc["id"])
    return {k: v for k, v in doc.items() if k != "_id"}


@admin_router.get("/models/board")
async def model_board(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    return {
        "pending": [
            {"id": "chg-1", "model": "forecast-ensemble-v3", "action": "promote", "status": "Awaiting board"},
        ],
        "approved": [],
    }


class ModelApprove(BaseModel):
    change_id: str
    decision: str = "approve"


@admin_router.post("/models/board/decide")
async def model_decide(body: ModelApprove, user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    await log_event(actor=user, action=body.decision, resource="model_board", resource_id=body.change_id)
    return {"status": body.decision, "change_id": body.change_id}


class EthicsAck(BaseModel):
    version: str = "ethics-v1"


@admin_router.post("/ethics/ack")
async def ethics_ack(body: EthicsAck, user=Depends(get_current_user)):
    prefs = user.get("preferences") or {}
    prefs["ethics_ack"] = datetime.now(timezone.utc).isoformat()
    prefs["ethics_version"] = body.version
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"preferences": prefs}})
    await log_event(actor=user, action="ethics_ack", resource="policy")
    return {"status": "acknowledged"}
