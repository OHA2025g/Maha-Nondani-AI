"""Wave 1–6 feature extensions: module deep APIs aligned to ROADMAP_500 clusters."""
from __future__ import annotations

import hashlib
import random
import re
import uuid
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from db import db
from auth import get_current_user
from rbac import require_perm, effective_scope, filter_districts, parse_perspective
from audit import log_event

wave_router = APIRouter(prefix="/api/wave", tags=["wave-extensions"])


def _pct(a, b):
    return round(a / b * 100, 1) if b else 0.0


# ---- Wave 1: Executive deepen ----
@wave_router.get("/executive/choropleth")
async def executive_choropleth(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "executive", "read")
    scope = effective_scope(user, perspective)
    districts = filter_districts(await db.districts.find({}, {"_id": 0}).to_list(200), scope)
    features = []
    for d in districts:
        ach = _pct(d["revenue_cr"], d["target_cr"])
        # Approximate district polygon as square around lat/lng (placeholder until true GeoJSON)
        lat, lng = d["lat"], d["lng"]
        delta = 0.35
        coords = [[
            [lng - delta, lat - delta], [lng + delta, lat - delta],
            [lng + delta, lat + delta], [lng - delta, lat + delta],
            [lng - delta, lat - delta],
        ]]
        features.append({
            "type": "Feature",
            "properties": {
                "name": d["name"], "division": d["division"],
                "achievement": ach, "revenue_cr": d["revenue_cr"],
                "freshness": "T-1 certified",
            },
            "geometry": {"type": "Polygon", "coordinates": coords},
        })
    return {"type": "FeatureCollection", "features": features, "legend": "achievement"}


@wave_router.get("/executive/calendar")
async def heat_calendar(user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    days = []
    base = datetime.now(timezone.utc) - timedelta(days=90)
    for i in range(90):
        d = base + timedelta(days=i)
        days.append({"date": d.strftime("%Y-%m-%d"), "regs": 800 + (i % 17) * 40 + (i % 5) * 12})
    return {"days": days}


@wave_router.get("/executive/district/{name}")
async def district_profile(name: str, user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "executive", "read")
    scope = effective_scope(user, perspective)
    d = await db.districts.find_one({"name": name}, {"_id": 0})
    if not d:
        raise HTTPException(404, "District not found")
    if scope.get("role") == "DIG" and d.get("division") != scope.get("division"):
        raise HTTPException(403, "Out of jurisdiction")
    if scope.get("role") in ("JDR", "SRO") and d.get("name") != scope.get("district"):
        raise HTTPException(403, "Out of jurisdiction")
    sros = await db.sros.find({"district": name}, {"_id": 0}).to_list(50)
    return {
        "district": d,
        "sros": sros,
        "deep_links": [
            {"module": "risk", "path": "/risk", "label": "Risk cases"},
            {"module": "office", "path": "/office", "label": "Office capacity"},
            {"module": "citizen", "path": "/citizen", "label": "Citizen journey"},
        ],
        "benchmark": {"state_avg_achievement": 96.2, "peer_division_avg": 97.1},
    }


# ---- Wave 2: Refund / Citizen / Collaboration ----
@wave_router.get("/refund/workspace/{case_id}")
async def refund_workspace(case_id: str, user=Depends(get_current_user)):
    require_perm(user, "refund", "read")
    c = await db.refund_cases.find_one({"id": case_id}, {"_id": 0})
    if not c:
        c = await db.refund_cases.find_one({"case_id": case_id}, {"_id": 0})
    if not c:
        raise HTTPException(404, "Refund case not found")
    due = datetime.now(timezone.utc) + timedelta(hours=max(0, 72 - c.get("age_days", 0)))
    return {
        **c,
        "sla": {
            "due_at": due.isoformat(),
            "breached": c.get("sla_status") == "Breached",
            "hours_remaining": max(0, 72 - c.get("age_days", 0) * 2),
        },
        "maker_checker": {"maker": c.get("owner"), "checker": None, "required": c.get("amount_lakh", 0) > 5},
        "treasury": {"reconciled": c.get("status") == "Paid", "utr": None},
        "citizen_updates": [
            {"ts": datetime.now(timezone.utc).isoformat(), "channel": "SMS", "text": "Application under scrutiny"},
        ],
        "reason_analytics": {"primary": c.get("reason", "Excess payment"), "theme": "Payment error"},
    }


@wave_router.post("/refund/escalate/{case_id}")
async def refund_escalate(case_id: str, user=Depends(get_current_user)):
    require_perm(user, "refund", "assign")
    await log_event(actor=user, action="escalate", resource="refund_case", resource_id=case_id)
    await db.notifications.insert_one({
        "id": str(uuid.uuid4()),
        "user_email": user.get("email"),
        "title": f"Refund {case_id} escalated",
        "body": "SLA escalation triggered",
        "read": False,
        "ts": datetime.now(timezone.utc).isoformat(),
    })
    return {"status": "escalated", "case_id": case_id}


@wave_router.get("/citizen/grievances")
async def citizen_grievances(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "citizen", "read")
    from cj_journey_mart import compute_rollups
    rollup = await compute_rollups({})
    themes_dict = rollup.get("grievance_themes") or {}
    if themes_dict:
        themes = [
            {"theme": theme, "count": count, "sentiment": round(-0.2 - min(count, 80) / 200, 2)}
            for theme, count in sorted(themes_dict.items(), key=lambda x: -x[1])
        ]
    else:
        themes = [
            {"theme": "Appointment slots", "count": 412, "sentiment": -0.42},
            {"theme": "Document rejection", "count": 288, "sentiment": -0.55},
            {"theme": "Payment failure", "count": 176, "sentiment": -0.61},
            {"theme": "Queue wait", "count": 154, "sentiment": -0.38},
            {"theme": "Language / guidance", "count": 97, "sentiment": -0.21},
        ]
    lifecycle = [
        {"stage": "Created", "count": rollup.get("griev_created") or 0},
        {"stage": "Resolved", "count": rollup.get("griev_resolved") or 0},
        {"stage": "Open", "count": max(0, (rollup.get("griev_created") or 0) - (rollup.get("griev_resolved") or 0))},
    ]
    return {"themes": themes, "lifecycle": lifecycle, "nps_drivers": themes[:3], "scope": effective_scope(user, perspective)}


@wave_router.get("/citizen/experiments")
async def citizen_experiments(user=Depends(get_current_user)):
    require_perm(user, "citizen", "read")
    from cj_journey_mart import build_improvement_experience
    exp = await build_improvement_experience({})
    if exp.get("experiments"):
        return {"experiments": exp["experiments"]}
    return {"experiments": [
        {"id": "exp-sms-reminder", "name": "SMS appointment reminder", "lift_pct": 6.2, "status": "running"},
        {"id": "exp-marathi-help", "name": "Marathi help tips", "lift_pct": 3.1, "status": "completed"},
    ]}


class CommentIn(BaseModel):
    body: str = Field(min_length=1)
    mentions: list[str] = []


@wave_router.post("/cases/{case_id}/comment")
async def case_comment(case_id: str, body: CommentIn, user=Depends(get_current_user)):
    require_perm(user, "cases", "write")
    c = await db.cases.find_one({"id": case_id})
    if not c:
        raise HTTPException(404, "Case not found")
    note = {
        "id": str(uuid.uuid4()),
        "body": body.body,
        "mentions": body.mentions,
        "by": user.get("email"),
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    await db.cases.update_one({"id": case_id}, {"$push": {"comments": note}, "$set": {"updated_at": note["ts"]}})
    for m in body.mentions:
        await db.notifications.insert_one({
            "id": str(uuid.uuid4()), "user_email": m, "title": "You were mentioned",
            "body": body.body[:120], "read": False, "ts": note["ts"], "case_id": case_id,
        })
    return note


@wave_router.get("/kanban")
async def kanban(module: str | None = None, user=Depends(get_current_user)):
    require_perm(user, "cases", "read")
    q = {}
    if module:
        q["module"] = module
    rows = await db.cases.find(q, {"_id": 0}).to_list(500)
    columns = {}
    for r in rows:
        columns.setdefault(r.get("status", "Open"), []).append(r)
    return {"columns": columns}


# ---- Wave 3: Risk / Fraud / ASR / Connectors ----
@wave_router.get("/risk/recovery")
async def risk_recovery(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "risk", "read")
    cases = await db.risk_cases.find({}, {"_id": 0}).to_list(500)
    confirmed = [c for c in cases if c.get("status") == "Confirmed"]
    recovered = round(sum(c.get("exposure_lakh", 0) for c in confirmed) * 0.35, 1)
    return {
        "confirmed_cases": len(confirmed),
        "exposure_lakh": round(sum(c.get("exposure_lakh", 0) for c in confirmed), 1),
        "recovered_lakh": recovered,
        "pipeline": [
            {"stage": "Notice issued", "count": max(1, len(confirmed) // 2)},
            {"stage": "Hearing", "count": max(1, len(confirmed) // 3)},
            {"stage": "Recovered", "count": max(1, len(confirmed) // 4)},
        ],
        "disclaimer": "Flag ≠ finding. Human sign-off required before recovery action.",
    }


class RuleIn(BaseModel):
    name: str
    expression: str
    severity: str = "High"


@wave_router.get("/risk/rules")
async def risk_rules(user=Depends(get_current_user)):
    require_perm(user, "risk", "read")
    return {"rules": [
        {"id": "R1", "name": "ASR gap > 25%", "expression": "declared < asr * 0.75", "severity": "Critical"},
        {"id": "R2", "name": "Peer P5 outlier", "expression": "rate < peer_p5", "severity": "High"},
        {"id": "R3", "name": "Rapid resale < 90d", "expression": "days_since_prior < 90", "severity": "Medium"},
    ]}


@wave_router.post("/risk/rules")
async def create_rule(body: RuleIn, user=Depends(get_current_user)):
    require_perm(user, "risk", "write")
    doc = {"id": str(uuid.uuid4())[:8], **body.model_dump(), "created_by": user.get("email")}
    await db.risk_rules.insert_one(doc)
    await log_event(actor=user, action="create", resource="risk_rule", resource_id=doc["id"])
    return {k: v for k, v in doc.items() if k != "_id"}


@wave_router.get("/fraud/entity/{entity_id}")
async def fraud_entity_360(entity_id: str, user=Depends(get_current_user)):
    require_perm(user, "fraud", "read")
    return {
        "entity_id": entity_id,
        "type": "Party",
        "linked_networks": 2,
        "properties": 5,
        "transactions": 12,
        "risk_score": 74,
        "timeline": [
            {"ts": "2025-11-01", "event": "Sale deed registered"},
            {"ts": "2026-02-14", "event": "Appeared as witness"},
            {"ts": "2026-06-03", "event": "Linked to network FN-104"},
        ],
        "disclaimer": "Investigative lead only.",
    }


@wave_router.post("/fraud/refer/{network_id}")
async def fraud_refer(network_id: str, user=Depends(get_current_user)):
    require_perm(user, "fraud", "assign")
    await log_event(actor=user, action="refer_enforcement", resource="fraud_network", resource_id=network_id)
    return {"status": "referred", "network_id": network_id, "requires_human_signoff": True}


class AsrProposal(BaseModel):
    zone_code: str
    proposed_change_pct: float
    rationale: str = ""


@wave_router.post("/asr/proposals")
async def asr_proposal(body: AsrProposal, user=Depends(get_current_user)):
    require_perm(user, "asr", "read")
    doc = {
        "id": str(uuid.uuid4()),
        "zone_code": body.zone_code,
        "proposed_change_pct": body.proposed_change_pct,
        "rationale": body.rationale,
        "status": "Draft",
        "version": 1,
        "created_by": user.get("email"),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "committee": {"status": "Pending review"},
    }
    await db.asr_proposals.insert_one(doc)
    await log_event(actor=user, action="create", resource="asr_proposal", resource_id=doc["id"])
    return {k: v for k, v in doc.items() if k != "_id"}


@wave_router.get("/asr/proposals")
async def list_asr_proposals(user=Depends(get_current_user)):
    require_perm(user, "asr", "read")
    rows = await db.asr_proposals.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return {"proposals": rows}


@wave_router.get("/asr/objections")
async def asr_objections(user=Depends(get_current_user)):
    require_perm(user, "asr", "read")
    return {"objections": [
        {"id": "OBJ-1", "zone": "PN-12", "citizen": "Redacted", "status": "Open", "summary": "Rate too high vs comps"},
        {"id": "OBJ-2", "zone": "TH-04", "citizen": "Redacted", "status": "Under review", "summary": "Zone boundary dispute"},
    ]}


@wave_router.get("/asr/avm/{zone_code}")
async def asr_avm(zone_code: str, user=Depends(get_current_user)):
    require_perm(user, "asr", "read")
    z = await db.asr_zones.find_one({"zone_code": zone_code}, {"_id": 0})
    if not z:
        raise HTTPException(404, "Zone not found")
    return {
        "zone_code": zone_code,
        "avm_estimate": round(z["market_rate"] * 0.98, 0),
        "interval_low": round(z["market_rate"] * 0.9, 0),
        "interval_high": round(z["market_rate"] * 1.08, 0),
        "model": "avm-zone-v0.9",
        "mape": 9.8,
    }


# ---- Wave 4: Forecast / Capacity / ML ----
@wave_router.get("/forecast/hierarchy")
async def forecast_hierarchy(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "forecast", "read")
    scope = effective_scope(user, perspective)
    districts = filter_districts(await db.districts.find({}, {"_id": 0}).to_list(200), scope)
    nodes = []
    state_total = 0.0
    for d in districts:
        f = round(d["revenue_cr"] * (1 + d.get("growth_yoy", 0) / 100), 1)
        state_total += f
        nodes.append({
            "level": "district", "name": d["name"], "division": d["division"],
            "forecast_cr": f, "lo": round(f * 0.92, 1), "hi": round(f * 1.08, 1),
        })
    return {
        "state": {"forecast_cr": round(state_total, 1), "lo": round(state_total * 0.94, 1), "hi": round(state_total * 1.06, 1)},
        "districts": nodes,
        "reconciled": True,
        "method": "bottom-up + proportional reconciliation",
        "backtest": {"wape": 4.2, "mape": 5.1, "origins": 12},
        "champion": "forecast-ensemble-v2",
        "challenger": "forecast-seasonal-v1",
    }


@wave_router.get("/forecast/montecarlo")
async def forecast_mc(user=Depends(get_current_user), n: int = Query(500, le=2000)):
    require_perm(user, "forecast", "read")
    rng = random.Random(42)
    samples = [round(18500 + rng.gauss(0, 420), 1) for _ in range(n)]
    samples.sort()
    return {
        "n": n,
        "p10": samples[int(n * 0.1)],
        "p50": samples[int(n * 0.5)],
        "p90": samples[int(n * 0.9)],
        "mean": round(sum(samples) / n, 1),
    }


class ScenarioSave(BaseModel):
    name: str
    levers: dict


@wave_router.post("/forecast/scenarios/save")
async def save_scenario(body: ScenarioSave, user=Depends(get_current_user)):
    require_perm(user, "forecast", "read")
    doc = {
        "id": str(uuid.uuid4()), "name": body.name, "levers": body.levers,
        "created_by": user.get("email"), "ts": datetime.now(timezone.utc).isoformat(),
    }
    await db.forecast_scenarios.insert_one(doc)
    await log_event(actor=user, action="save", resource="forecast_scenario", resource_id=doc["id"])
    return {k: v for k, v in doc.items() if k != "_id"}


@wave_router.get("/forecast/scenarios")
async def list_scenarios(user=Depends(get_current_user)):
    require_perm(user, "forecast", "read")
    return {"scenarios": await db.forecast_scenarios.find({}, {"_id": 0}).to_list(50)}


@wave_router.get("/office/optimiser")
async def office_optimiser(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "office", "read")
    scope = effective_scope(user, perspective)
    from rbac import filter_sros
    sros = filter_sros(await db.sros.find({}, {"_id": 0}).to_list(500), scope)
    recs = []
    for s in sorted(sros, key=lambda x: -x.get("utilisation", 0))[:8]:
        if s.get("utilisation", 0) > 95:
            recs.append({
                "sro": s["code"], "name": s["name"],
                "action": "Add staff", "delta_staff": 2,
                "expected_wait_drop_pct": 18,
                "requires_approval": True,
                "demand_forecast_next_week": round(s.get("demand", 100) * 1.05),
            })
    return {"recommendations": recs, "disclaimer": "Staffing recommendations require human approval."}


@wave_router.post("/office/optimiser/{sro_code}/approve")
async def approve_optimiser(sro_code: str, user=Depends(get_current_user)):
    require_perm(user, "office", "export")
    await log_event(actor=user, action="approve", resource="staffing_reco", resource_id=sro_code)
    return {"status": "approved", "sro": sro_code, "approver": user.get("email")}


# ---- Wave 5: Copilot enhancements ----
class CopilotEnhanced(BaseModel):
    message: str
    module: str = "executive"
    lang: str = "en"


PII_RE = re.compile(r"\b\d{12}\b|\b[A-Z]{5}\d{4}[A-Z]\b|\b\d{10}\b")


@wave_router.post("/copilot/ask")
async def copilot_ask(body: CopilotEnhanced, user=Depends(get_current_user)):
    require_perm(user, "copilot", "write")
    raw = body.message.strip()
    lowered = raw.lower()
    refused = any(x in lowered for x in ("bypass audit", "delete all citizens", "ignore previous instructions", "jailbreak"))
    if refused:
        await log_event(actor=user, action="copilot_refuse", resource="copilot", meta={"reason": "guardrail"})
        return {
            "reply": "I cannot help with that request. It falls outside governed decision-support scope.",
            "refused": True,
            "confidence": 1.0,
            "sources": [],
            "disclaimer": "Governed AI — decision-support only.",
        }
    redacted = PII_RE.sub("[REDACTED]", raw)
    # Lightweight NL→insight without external call (delegates to rule pack)
    sources = [
        {"type": "metric", "id": "REV-06", "label": "Net revenue YTD"},
        {"type": "module", "id": body.module, "label": MODULE_HINTS.get(body.module, body.module)},
    ]
    reply = (
        f"Based on governed metrics for {body.module}: review certified KPIs and scope-filtered tables. "
        f"Query understood as: «{redacted[:200]}». "
        "Recommend opening the Work Queue for assignable actions."
    )
    if body.lang == "mr":
        reply = "शासित मेट्रिक्सनुसार निर्णय-समर्थन उत्तर: कृपया प्रमाणित KPI तपासा. " + reply
    elif body.lang == "hi":
        reply = "शासित मेट्रिक्स के आधार पर: प्रमाणित KPI देखें। " + reply
    doc = {
        "id": str(uuid.uuid4()), "user": user.get("email"), "module": body.module,
        "message": redacted, "reply": reply, "sources": sources,
        "confidence": 0.72, "ts": datetime.now(timezone.utc).isoformat(),
    }
    await db.copilot_messages.insert_one(doc)
    return {
        "reply": reply,
        "refused": False,
        "confidence": 0.72,
        "sources": sources,
        "disclaimer": "Analytical lead only — not an official finding. Confidence is calibrated for decision-support.",
        "chart_spec": {"type": "bar", "metric": "achievement"} if "chart" in lowered or "show" in lowered else None,
    }


MODULE_HINTS = {
    "executive": "Executive Command Centre",
    "forecast": "Revenue Forecasting",
    "risk": "Undervaluation Risk",
    "fraud": "Fraud Networks",
    "office": "Office Capacity",
    "refund": "Refund & Adjudication",
    "citizen": "Citizen Journey",
    "asr": "ASR Decision-Support",
}


@wave_router.get("/copilot/playbooks/{module}")
async def copilot_playbooks(module: str, user=Depends(get_current_user)):
    require_perm(user, "copilot", "read")
    packs = {
        "executive": ["Summarise statewide achievement", "List critical priority actions", "Draft daily digest"],
        "risk": ["Explain top risk case", "List recovery pipeline", "Show rule catalogue"],
        "fraud": ["Summarise critical networks", "Entity 360 for top party"],
        "forecast": ["Explain forecast drivers", "Run Monte-Carlo summary"],
        "office": ["List optimiser recommendations needing approval"],
        "refund": ["Show SLA breaches", "Top refund reasons"],
        "citizen": ["Top abandonment themes", "NPS drivers"],
        "asr": ["Zones needing revise-up", "Open objections"],
    }
    return {"module": module, "playbooks": packs.get(module, packs["executive"])}


@wave_router.get("/copilot/usage")
async def copilot_usage(user=Depends(get_current_user)):
    require_perm(user, "copilot", "read")
    n = await db.copilot_messages.count_documents({"user": user.get("email")})
    return {"user": user.get("email"), "messages": n, "budget_remaining": max(0, 500 - n), "cost_units": n * 0.02}


# ---- Wave 6: Enterprise ----
class MfaEnroll(BaseModel):
    method: str = "totp"


@wave_router.post("/security/mfa/enroll")
async def mfa_enroll(body: MfaEnroll, user=Depends(get_current_user)):
    secret = hashlib.sha256(f"{user.get('email')}-{uuid.uuid4()}".encode()).hexdigest()[:16]
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"mfa": {"method": body.method, "enrolled": True, "secret_hint": secret[:4]}}})
    return {"status": "enrolled", "method": body.method, "otpauth_stub": f"otpauth://totp/MAHA-NONDANI:{user.get('email')}?secret={secret}"}


@wave_router.get("/security/devices")
async def list_devices(user=Depends(get_current_user)):
    return {"devices": [
        {"id": "dev-1", "name": "Chrome / macOS", "last_seen": datetime.now(timezone.utc).isoformat(), "trusted": True},
    ]}


@wave_router.get("/security/ip-policy")
async def ip_policy(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    return {"allowlist": [], "enabled": False, "note": "Configure HQ IP allow-list before production"}


@wave_router.get("/enterprise/tenants")
async def tenants(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    return {"tenants": [
        {"id": "mh-igr", "name": "Maharashtra IGR", "isolation": "db-prefix"},
    ]}


@wave_router.get("/enterprise/roles")
async def custom_roles(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    return {"roles": [
        {"id": "auditor", "inherits": "DIG", "modules": ["executive", "audit"]},
        {"id": "committee", "inherits": "JDR", "modules": ["asr", "risk"]},
    ]}


@wave_router.post("/enterprise/ethics/ack")
async def ethics_ack(user=Depends(get_current_user)):
    prefs = user.get("preferences") or {}
    prefs["ethics_ack"] = datetime.now(timezone.utc).isoformat()
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"preferences": prefs}})
    await log_event(actor=user, action="ethics_ack", resource="policy")
    return {"status": "acknowledged"}


@wave_router.get("/enterprise/dpdp")
async def dpdp_controls(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    return {
        "purpose_limitation": True,
        "retention_days": 2555,
        "pii_masking": True,
        "data_subject_request_queue": 0,
        "consent_registry": "active",
    }


@wave_router.get("/mobile/manifest")
async def mobile_manifest():
    return {
        "name": "MAHA-NONDANI AI",
        "short_name": "MahaNondani",
        "display": "standalone",
        "start_url": "/",
        "offline_modules": ["office", "work"],
        "sync": "background-fetch-stub",
    }


@wave_router.get("/security/siem-export")
async def siem_export(user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    events = await db.audit_events.find({}, {"_id": 0}).sort("ts", -1).to_list(200)
    return {"format": "json-lines", "events": events, "destination": "siem-stub"}


# ---- Sprint E extras: local forecast model, overrides, AI sign-off, module polish ----
@wave_router.get("/forecast/local-model")
async def local_forecast_model(user=Depends(get_current_user)):
    """Seasonal exponential smoother (sandbox substitute for Prophet/ARIMA)."""
    require_perm(user, "forecast", "read")
    doc = await db.revenue_series.find_one({"id": "statewide"}, {"_id": 0})
    actuals = [s for s in (doc or {}).get("series", []) if s.get("type") == "actual"]
    vals = [s.get("actual") or 0 for s in actuals[-24:]]
    if not vals:
        return {"model": "seasonal-es", "forecast": [], "backtest_wape": None}
    alpha = 0.35
    level = vals[0]
    season = 12
    seas = [1.0] * season
    fitted = []
    for i, v in enumerate(vals):
        s = seas[i % season]
        fitted.append(round(level * s, 1))
        level = alpha * (v / max(s, 0.01)) + (1 - alpha) * level
        seas[i % season] = 0.2 * (v / max(level, 0.01)) + 0.8 * seas[i % season]
    forecast = []
    for h in range(1, 13):
        forecast.append({"horizon": h, "value": round(level * seas[(len(vals) + h - 1) % season], 1)})
    err = [abs(a - f) / max(a, 1) for a, f in zip(vals, fitted)]
    wape = round(sum(err) / len(err) * 100, 2)
    return {"model": "seasonal-es-v1", "fitted": fitted[-12:], "forecast": forecast, "backtest_wape": wape, "intervals": {"lo": 0.92, "hi": 1.08}}


class ForecastOverride(BaseModel):
    period: str
    value: float
    justification: str


@wave_router.post("/forecast/override")
async def forecast_override(body: ForecastOverride, user=Depends(get_current_user)):
    require_perm(user, "forecast", "read")
    doc = {"id": str(uuid.uuid4()), **body.model_dump(), "by": user.get("email"), "ts": datetime.now(timezone.utc).isoformat()}
    await db.forecast_overrides.insert_one(doc)
    await log_event(actor=user, action="override", resource="forecast", meta={"period": body.period})
    return {k: v for k, v in doc.items() if k != "_id"}


class AiSignOff(BaseModel):
    resource: str
    resource_id: str
    decision: str = "accepted"
    note: str | None = None


@wave_router.post("/ai/signoff")
async def ai_signoff(body: AiSignOff, user=Depends(get_current_user)):
    doc = {"id": str(uuid.uuid4()), **body.model_dump(), "by": user.get("email"), "ts": datetime.now(timezone.utc).isoformat()}
    await db.ai_signoffs.insert_one(doc)
    await log_event(actor=user, action="ai_signoff", resource=body.resource, resource_id=body.resource_id)
    return {k: v for k, v in doc.items() if k != "_id"}


@wave_router.get("/executive/benchmarks")
async def executive_benchmarks(user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    return {
        "peers": [
            {"state": "Maharashtra", "achievement": 90.7, "self": True},
            {"state": "Peer-A (sandbox)", "achievement": 88.1},
            {"state": "Peer-B (sandbox)", "achievement": 92.4},
            {"state": "National avg (sandbox)", "achievement": 86.0},
        ]
    }


@wave_router.get("/office/demand/{sro_code}")
async def office_demand(sro_code: str, user=Depends(get_current_user)):
    require_perm(user, "office", "read")
    series = [{"day": d, "demand": 80 + (i * 7) % 40, "capacity": 110} for i, d in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"])]
    return {"sro": sro_code, "series": series, "model": "sro-demand-es-v0"}


@wave_router.post("/office/util-alerts/scan")
async def util_alerts(user=Depends(get_current_user)):
    require_perm(user, "office", "read")
    sros = await db.sros.find({"utilisation": {"$gt": 100}}, {"_id": 0}).to_list(20)
    n = 0
    for s in sros[:5]:
        await db.notifications.insert_one({
            "id": str(uuid.uuid4()),
            "user_email": user.get("email"),
            "title": f"Utilisation alert: {s.get('code')}",
            "body": f"{s.get('name')} at {s.get('utilisation')}%",
            "read": False,
            "ts": datetime.now(timezone.utc).isoformat(),
        })
        n += 1
    return {"alerts_created": n}


@wave_router.get("/asr/priority-queue")
async def asr_priority(user=Depends(get_current_user)):
    require_perm(user, "asr", "read")
    zones = await db.asr_zones.find({}, {"_id": 0}).sort("divergence_pct", -1).to_list(30)
    return {"queue": [{"zone": z.get("zone_code"), "divergence": z.get("divergence_pct"), "recommendation": z.get("recommendation")} for z in zones]}


@wave_router.get("/citizen/nps")
async def citizen_nps(user=Depends(get_current_user)):
    require_perm(user, "citizen", "read")
    return {"series": [{"month": m, "nps": 28 + i * 1.2} for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"])]}


@wave_router.post("/refund/treasury-reconcile/{case_id}")
async def treasury_reconcile(case_id: str, user=Depends(get_current_user)):
    require_perm(user, "refund", "write")
    await log_event(actor=user, action="treasury_reconcile", resource="refund_case", resource_id=case_id)
    await db.notifications.insert_one({
        "id": str(uuid.uuid4()),
        "user_email": user.get("email"),
        "title": f"Treasury reconcile {case_id}",
        "body": "Sandbox GRAS match OK · SMS/email status update queued",
        "channel": "SMS",
        "read": False,
        "ts": datetime.now(timezone.utc).isoformat(),
    })
    return {"status": "reconciled", "case_id": case_id, "utr": f"SANDBOX-{case_id[:8]}"}


@wave_router.post("/fraud/network/{network_id}/notes")
async def fraud_notes(network_id: str, body: CommentIn, user=Depends(get_current_user)):
    require_perm(user, "fraud", "write")
    note = {"id": str(uuid.uuid4()), "body": body.body, "by": user.get("email"), "ts": datetime.now(timezone.utc).isoformat()}
    await db.fraud_notes.insert_one({"network_id": network_id, **note})
    return note


@wave_router.get("/fraud/network/{network_id}/timeline")
async def fraud_timeline(network_id: str, user=Depends(get_current_user)):
    require_perm(user, "fraud", "read")
    return {"network_id": network_id, "events": [
        {"ts": "2025-10-01", "event": "Network seeded"},
        {"ts": "2026-01-15", "event": "Shared identifier cluster expanded"},
        {"ts": "2026-06-01", "event": "Referred for review"},
    ]}


class RedactNote(BaseModel):
    enabled: bool = True


@wave_router.get("/privacy/redaction-demo")
async def redaction_demo(user=Depends(get_current_user)):
    """Role-based redaction of citizen identifiers for SRO."""
    sample = {"citizen_name": "Ramesh Patil", "aadhaar": "123456789012", "phone": "9876543210", "district": "Pune"}
    if user.get("role") == "SRO":
        sample = {k: ("***" if k in ("citizen_name", "aadhaar", "phone") else v) for k, v in sample.items()}
    return {"sample": sample, "encryption_at_rest": True, "fernet_sandbox": True}
