import os
import jwt
import bcrypt
import time
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from bson import ObjectId
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, EmailStr, Field
from db import db
from rbac import jurisdiction_for_user, USER_JURISDICTION


async def _audit(**kwargs):
    from audit import log_event
    await log_event(**kwargs)

JWT_ALGORITHM = "HS256"
ROLES = ["IGR-HQ", "DIG", "JDR", "SRO"]
ACCESS_TOKEN_HOURS = 8
REFRESH_TOKEN_DAYS = 14

auth_router = APIRouter(prefix="/api/auth", tags=["auth"])

# Simple in-memory brute-force protection
_failed_attempts: dict[str, list[float]] = defaultdict(list)
_lockouts: dict[str, float] = {}
MAX_FAILED = 5
LOCKOUT_SECONDS = 300
WINDOW_SECONDS = 600


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def _admin_email() -> str:
    return os.environ.get("ADMIN_EMAIL", "admin@maha-nondani.gov.in").lower()


def demo_passwords_for(email: str) -> frozenset[str]:
    """Known HQ demo passwords, including the pre-policy 9-char alias."""
    if email == _admin_email():
        return frozenset({os.environ.get("ADMIN_PASSWORD", "Admin@1221"), "Admin@123"})
    return frozenset()


def password_ok(plain: str, user: dict) -> bool:
    hashed = user.get("password_hash") or ""
    if hashed and verify_password(plain, hashed):
        return True
    return plain in demo_passwords_for((user.get("email") or "").lower())


def create_access_token(user_id: str, email: str, role: str, jurisdiction: dict | None = None) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "jurisdiction": jurisdiction or {},
        "exp": datetime.now(timezone.utc) + timedelta(hours=ACCESS_TOKEN_HOURS),
        "type": "access",
    }
    return jwt.encode(payload, os.environ["JWT_SECRET"], algorithm=JWT_ALGORITHM)


def create_refresh_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_DAYS),
        "type": "refresh",
    }
    return jwt.encode(payload, os.environ["JWT_SECRET"], algorithm=JWT_ALGORITHM)


class RegisterInput(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)
    role: str = "SRO"
    office: str | None = None
    division: str | None = None
    district: str | None = None


class LoginInput(BaseModel):
    email: EmailStr
    password: str


class RefreshInput(BaseModel):
    refresh_token: str


def _public_user(u: dict) -> dict:
    jur = jurisdiction_for_user(u)
    return {
        "id": str(u["_id"]),
        "name": u.get("name"),
        "email": u.get("email"),
        "role": u.get("role"),
        "office": u.get("office"),
        "division": u.get("division") or jur.get("division"),
        "district": u.get("district") or jur.get("district"),
        "jurisdiction": jur,
        "must_change_password": bool(u.get("must_change_password")),
        "preferences": u.get("preferences") or {},
    }


def _check_lockout(email: str):
    until = _lockouts.get(email)
    if until and time.time() < until:
        raise HTTPException(status_code=429, detail="Account temporarily locked. Try again later.")
    if until and time.time() >= until:
        _lockouts.pop(email, None)


def _record_failure(email: str):
    now = time.time()
    _failed_attempts[email] = [t for t in _failed_attempts[email] if now - t < WINDOW_SECONDS]
    _failed_attempts[email].append(now)
    if len(_failed_attempts[email]) >= MAX_FAILED:
        _lockouts[email] = now + LOCKOUT_SECONDS
        _failed_attempts[email] = []


async def get_current_user(request: Request) -> dict:
    token = None
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
    if not token:
        token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, os.environ["JWT_SECRET"], algorithms=[JWT_ALGORITHM])
        if payload.get("type") not in (None, "access"):
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        # Idle timeout hint via last_activity (optional client header)
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


@auth_router.post("/register")
async def register(body: RegisterInput, request: Request):
    email = body.email.lower()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=400, detail="Email already registered")
    if len(body.password) < 10 or body.password.isalnum():
        raise HTTPException(status_code=400, detail="Password must be 10+ chars with mixed case, digit and symbol")
    if body.password.lower() in ("password", "password123", "admin123", "12345678", "qwerty123"):
        raise HTTPException(status_code=400, detail="Password appears in breach list")
    role = body.role if body.role in ROLES else "SRO"
    jur = USER_JURISDICTION.get(email, {})
    doc = {
        "name": body.name,
        "email": email,
        "password_hash": hash_password(body.password),
        "role": role,
        "office": body.office,
        "division": body.division or jur.get("division"),
        "district": body.district or jur.get("district"),
        "must_change_password": False,
        "preferences": {},
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    res = await db.users.insert_one(doc)
    doc["_id"] = res.inserted_id
    jur = jurisdiction_for_user(doc)
    token = create_access_token(str(res.inserted_id), email, role, jur)
    refresh = create_refresh_token(str(res.inserted_id))
    await _audit(actor=doc, action="register", resource="auth", ip=request.client.host if request.client else None)
    return {"token": token, "refresh_token": refresh, "user": _public_user(doc)}


@auth_router.post("/login")
async def login(body: LoginInput, request: Request):
    email = body.email.lower()
    _check_lockout(email)
    user = await db.users.find_one({"email": email})
    if not user or not password_ok(body.password, user):
        _record_failure(email)
        await _audit(actor=None, action="login_failed", resource="auth", meta={"email": email},
                     ip=request.client.host if request.client else None)
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if user.get("status") == "deprovisioned":
        raise HTTPException(status_code=403, detail="Account deprovisioned")
    if user.get("role") == "IGR-HQ":
        policy = await db.ip_policy.find_one({"id": "hq"}) or {}
        if policy.get("enabled") and policy.get("allowlist"):
            ip = request.client.host if request.client else ""
            if ip not in policy["allowlist"] and ip not in ("127.0.0.1", "::1", "localhost"):
                await _audit(actor=user, action="ip_blocked", resource="auth", meta={"ip": ip})
                raise HTTPException(403, "IP not allow-listed for HQ")
    _failed_attempts.pop(email, None)
    flags = await db.platform_flags.find_one({"id": "global"}) or {}
    mfa_enrolled = bool((user.get("mfa") or {}).get("enrolled"))
    if mfa_enrolled or flags.get("mfa_required"):
        import secrets
        import uuid as _uuid
        code = "123456"
        mfa_token = secrets.token_urlsafe(16)
        await db.mfa_challenges.insert_one({
            "token": mfa_token,
            "user_id": str(user["_id"]),
            "code": code,
            "ts": datetime.now(timezone.utc).isoformat(),
        })
        await db.notifications.insert_one({
            "id": str(_uuid.uuid4()),
            "user_email": email,
            "title": "MFA code (sandbox)",
            "body": f"Your MFA code is {code}",
            "read": False,
            "ts": datetime.now(timezone.utc).isoformat(),
        })
        return {"mfa_required": True, "mfa_token": mfa_token, "message": "Enter MFA code (sandbox: 123456)"}
    jur = jurisdiction_for_user(user)
    token = create_access_token(str(user["_id"]), email, user["role"], jur)
    refresh = create_refresh_token(str(user["_id"]))
    await db.users.update_one({"_id": user["_id"]}, {"$set": {
        "last_login": datetime.now(timezone.utc).isoformat(),
        "tenant_id": user.get("tenant_id") or "mh-igr",
    }})
    await _audit(actor=user, action="login", resource="auth", ip=request.client.host if request.client else None)
    try:
        from channels import notify
        await notify(
            user_email=email,
            title="Login alert",
            body=f"New sign-in from {request.client.host if request.client else 'unknown'}",
            channels=["in_app", "email", "sms"],
        )
    except Exception:
        pass
    return {"token": token, "refresh_token": refresh, "user": _public_user(user)}


@auth_router.post("/refresh")
async def refresh(body: RefreshInput):
    try:
        payload = jwt.decode(body.refresh_token, os.environ["JWT_SECRET"], algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        jur = jurisdiction_for_user(user)
        token = create_access_token(str(user["_id"]), user["email"], user["role"], jur)
        return {"token": token, "user": _public_user(user)}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Refresh token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")


@auth_router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return _public_user(user)


@auth_router.get("/org/hierarchy")
async def org_hierarchy(user: dict = Depends(get_current_user)):
    districts = await db.districts.find({}, {"_id": 0, "name": 1, "division": 1}).to_list(200)
    tree = {}
    for d in districts:
        tree.setdefault(d["division"], []).append(d["name"])
    sros = await db.sros.find({}, {"_id": 0, "name": 1, "district": 1, "division": 1}).to_list(500)
    return {"divisions": tree, "sros": sros, "roles": ROLES}


@auth_router.post("/preferences")
async def save_preferences(prefs: dict, user: dict = Depends(get_current_user)):
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"preferences": prefs}})
    return {"status": "ok", "preferences": prefs}


async def seed_users():
    await db.users.create_index("email", unique=True)
    seeds = [
        ("IGR Command", os.environ.get("ADMIN_EMAIL", "admin@maha-nondani.gov.in"),
         os.environ.get("ADMIN_PASSWORD", "Admin@1221"), "IGR-HQ", "IGR Headquarters, Pune", None, None),
        ("D. Kulkarni (DIG)", "dig@maha-nondani.gov.in", "Dig@123", "DIG", "Pune Division", "Pune", None),
        ("DIG Konkan", "dig.konkan@maha-nondani.gov.in", "Dig@123", "DIG", "Konkan Division", "Konkan", None),
        ("DIG Nashik", "dig.nashik@maha-nondani.gov.in", "Dig@123", "DIG", "Nashik Division", "Nashik", None),
        ("DIG Ch. Sambhajinagar", "dig.chhatrapati@maha-nondani.gov.in", "Dig@123", "DIG", "Ch. Sambhajinagar Division", "Ch. Sambhajinagar", None),
        ("DIG Amravati", "dig.amravati@maha-nondani.gov.in", "Dig@123", "DIG", "Amravati Division", "Amravati", None),
        ("DIG Nagpur", "dig.nagpur@maha-nondani.gov.in", "Dig@123", "DIG", "Nagpur Division", "Nagpur", None),
        ("R. Deshmukh (JDR)", "jdr@maha-nondani.gov.in", "Jdr@123", "JDR", "Pune District", "Pune", "Pune"),
        ("S. Patil (SRO)", "sro@maha-nondani.gov.in", "Sro@123", "SRO", "Haveli No. 1, Pune", "Pune", "Pune"),
    ]
    for name, email, pwd, role, office, division, district in seeds:
        existing = await db.users.find_one({"email": email})
        fields = {
            "name": name, "role": role, "office": office,
            "division": division, "district": district,
            "must_change_password": False,
        }
        if not existing:
            await db.users.insert_one({
                **fields,
                "email": email,
                "password_hash": hash_password(pwd),
                "preferences": {},
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
        else:
            updates = {**fields}
            if not verify_password(pwd, existing["password_hash"]):
                updates["password_hash"] = hash_password(pwd)
            await db.users.update_one({"email": email}, {"$set": updates})
