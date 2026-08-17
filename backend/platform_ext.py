"""Platform extensions: search, feature flags, digests, model registry, i18n, SSO stubs."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from db import db
from auth import get_current_user
from rbac import require_perm, effective_scope, parse_perspective
from audit import log_event

platform_router = APIRouter(prefix="/api/platform", tags=["platform"])

FEATURE_FLAGS = {
    "copilot": True,
    "exports": True,
    "cases": True,
    "maintenance_mode": False,
    "mfa_required": False,
    "sso_enabled": False,
    "marathi_ui": True,
    "hindi_ui": True,
    "public_portal": False,
    "mobile_offline": False,
}

MODEL_REGISTRY = [
    {"id": "forecast-ensemble-v2", "module": "forecast", "status": "champion", "wape": 4.2, "trained_at": "2026-07-01"},
    {"id": "forecast-seasonal-v1", "module": "forecast", "status": "challenger", "wape": 5.1, "trained_at": "2026-05-12"},
    {"id": "risk-rules-v1.2", "module": "risk", "status": "champion", "precision": 78.4, "trained_at": "2026-06-20"},
    {"id": "fraud-graph-v1", "module": "fraud", "status": "champion", "precision": 71.0, "trained_at": "2026-06-01"},
    {"id": "avm-zone-v0.9", "module": "asr", "status": "pilot", "mape": 9.8, "trained_at": "2026-07-15"},
]

I18N = {
    "en": {
        "app_title": "MAHA-NONDANI AI",
        "command_centre": "Command Centre",
        "governed_ai": "Governed AI. Outputs are decision-support leads.",
        "work_queue": "Work Queue",
        "export": "Export",
        "profile": "Profile",
        "admin": "Administration",
        "search_placeholder": "Search districts, SROs, cases…",
    },
    "mr": {
        "app_title": "महा-नोंदणी AI",
        "command_centre": "कमांड सेंटर",
        "governed_ai": "शासित AI. आउटपुट केवळ निर्णय-समर्थन आहेत.",
        "work_queue": "कार्य रांग",
        "export": "निर्यात",
        "profile": "प्रोफाइल",
        "admin": "प्रशासन",
        "search_placeholder": "जिल्हे, SRO, प्रकरणे शोधा…",
    },
    "hi": {
        "app_title": "महा-नोंदणी AI",
        "command_centre": "कमांड सेंटर",
        "governed_ai": "शासित AI. आउटपुट केवल निर्णय-समर्थन हैं।",
        "work_queue": "कार्य कतार",
        "export": "निर्यात",
        "profile": "प्रोफ़ाइल",
        "admin": "प्रशासन",
        "search_placeholder": "ज़िला, SRO, मामले खोजें…",
    },
}


class SsoStart(BaseModel):
    provider: str = "maha-sso"


@platform_router.get("/flags")
async def flags(user=Depends(get_current_user)):
    return {"flags": FEATURE_FLAGS, "maintenance_banner": None if not FEATURE_FLAGS["maintenance_mode"] else "Scheduled maintenance window"}


@platform_router.get("/models")
async def models(user=Depends(get_current_user)):
    require_perm(user, "forecast", "read")
    return {"models": MODEL_REGISTRY}


@platform_router.get("/i18n/{lang}")
async def i18n_pack(lang: str):
    pack = I18N.get(lang) or I18N["en"]
    return {"lang": lang if lang in I18N else "en", "strings": pack}


@platform_router.get("/search")
async def semantic_search(q: str = Query(..., min_length=2), user=Depends(get_current_user),
                          perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "executive", "read")
    scope = effective_scope(user, perspective)
    ql = q.lower()
    hits = []
    for d in await db.districts.find({}, {"_id": 0, "name": 1, "division": 1, "revenue_cr": 1}).to_list(200):
        if ql in d["name"].lower() or ql in d["division"].lower():
            hits.append({"type": "district", "title": d["name"], "subtitle": d["division"], "path": "/", "meta": d})
    for s in await db.sros.find({}, {"_id": 0, "name": 1, "code": 1, "district": 1}).to_list(200):
        if ql in s["name"].lower() or ql in s["code"].lower():
            hits.append({"type": "sro", "title": s["name"], "subtitle": s["code"], "path": "/office", "meta": s})
    for c in await db.risk_cases.find({}, {"_id": 0}).to_list(100):
        blob = " ".join(str(c.get(k, "")) for k in ("id", "case_id", "district", "primary_reason"))
        if ql in blob.lower():
            hits.append({"type": "risk_case", "title": c.get("id") or c.get("case_id"), "subtitle": c.get("district"), "path": "/risk", "meta": c})
    await log_event(actor=user, action="search", resource="global", meta={"q": q, "hits": len(hits)})
    return {"query": q, "hits": hits[:30], "scope": scope}


@platform_router.get("/digest/daily")
async def daily_digest(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "executive", "read")
    scope = effective_scope(user, perspective)
    districts = await db.districts.find({}, {"_id": 0}).to_list(200)
    if scope.get("role") == "DIG" and scope.get("division"):
        districts = [d for d in districts if d.get("division") == scope["division"]]
    elif scope.get("role") in ("JDR", "SRO") and scope.get("district"):
        districts = [d for d in districts if d.get("name") == scope["district"]]
    rev = sum(d.get("revenue_cr", 0) for d in districts)
    tgt = sum(d.get("target_cr", 0) for d in districts)
    ach = round(rev / tgt * 100, 1) if tgt else 0
    return {
        "as_of": datetime.now(timezone.utc).isoformat(),
        "headline": f"Achievement {ach}% of target across {len(districts)} districts",
        "revenue_cr": round(rev, 0),
        "target_cr": round(tgt, 0),
        "actions_due": await db.cases.count_documents({"status": {"$in": ["Open", "Assigned", "Escalated"]}}),
    }


@platform_router.post("/sso/start")
async def sso_start(body: SsoStart, user=Depends(get_current_user)):
    if not FEATURE_FLAGS["sso_enabled"]:
        return {"status": "disabled", "message": "SSO provider integration pending Wave 6", "provider": body.provider}
    return {"status": "redirect", "url": f"https://sso.maharashtra.gov.in/authorize?client_id=maha-nondani&provider={body.provider}"}


@platform_router.get("/public/transparency")
async def public_transparency():
    """Aggregate-only public portal stub."""
    districts = await db.districts.find({}, {"_id": 0, "name": 1, "revenue_cr": 1, "registrations": 1}).to_list(200)
    return {
        "title": "IGR Maharashtra — Public Transparency (Aggregate)",
        "disclaimer": "No personal data. Aggregate figures only.",
        "statewide": {
            "revenue_cr": round(sum(d["revenue_cr"] for d in districts), 0),
            "registrations": sum(d["registrations"] for d in districts),
            "districts": len(districts),
        },
        "top_districts": sorted(districts, key=lambda d: -d["revenue_cr"])[:10],
    }


@platform_router.get("/opendata")
async def opendata():
    return {
        "datasets": [
            {"id": "district-revenue-aggregate", "format": "json", "pii": False},
            {"id": "registration-volumes-monthly", "format": "csv", "pii": False},
        ],
        "license": "Open Government Data — Maharashtra (aggregate)",
    }


class TourAck(BaseModel):
    tour_id: str = "onboarding-v1"


@platform_router.post("/onboarding/ack")
async def onboarding_ack(body: TourAck, user=Depends(get_current_user)):
    prefs = user.get("preferences") or {}
    prefs["tours"] = list(set((prefs.get("tours") or []) + [body.tour_id]))
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"preferences": prefs}})
    return {"status": "ok", "tours": prefs["tours"]}


@platform_router.get("/help")
async def help_centre():
    return {
        "articles": [
            {"id": "kpi-meaning", "title": "How to read governed KPIs"},
            {"id": "risk-lead", "title": "Risk flags are investigative leads"},
            {"id": "export", "title": "Exporting audited reports"},
            {"id": "rbac", "title": "Roles and jurisdiction scope"},
        ]
    }
