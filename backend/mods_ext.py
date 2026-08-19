"""Sprint 3 Copilot deepen + Sprint 5–8 module pending endpoints."""
from __future__ import annotations

import json
import math
import os
import re
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from db import db
from auth import get_current_user
from rbac import require_perm
from audit import log_event
from channels import notify

mods_router = APIRouter(prefix="/api/mods", tags=["modules-pending"])
CIRCULARS = Path(__file__).parent / "fixtures" / "circulars"


# ===================== Copilot deepen =====================
class NlChart(BaseModel):
    prompt: str
    module: str = "executive"


@mods_router.post("/copilot/nl-chart")
async def nl_chart(body: NlChart, user=Depends(get_current_user)):
    districts = await db.districts.find({}, {"_id": 0, "name": 1, "revenue_cr": 1}).to_list(36)
    top = sorted(districts, key=lambda d: -(d.get("revenue_cr") or 0))[:8]
    spec = {
        "type": "bar",
        "title": f"NL chart: {body.prompt[:60]}",
        "xKey": "name",
        "yKey": "revenue_cr",
        "data": [{"name": d["name"], "revenue_cr": d.get("revenue_cr")} for d in top],
    }
    await log_event(actor=user, action="nl_chart", resource="copilot")
    return {"spec": spec, "disclaimer": "Decision-support chart from governed metrics"}


@mods_router.post("/copilot/nl-table")
async def nl_table(body: NlChart, user=Depends(get_current_user)):
    q = body.prompt.lower()
    rows = await db.districts.find({}, {"_id": 0, "name": 1, "division": 1, "revenue_cr": 1, "achievement": 1}).to_list(36)
    if "pune" in q:
        rows = [r for r in rows if (r.get("division") or "").lower() == "pune" or "pune" in (r.get("name") or "").lower()]
    return {"columns": ["name", "division", "revenue_cr", "achievement"], "rows": rows[:20]}


@mods_router.get("/copilot/stream")
async def copilot_stream(message: str = "Summarise revenue", module: str = "executive", user=Depends(get_current_user)):
    async def gen():
        words = f"Sandbox stream for {module}: {message}. Statewide performance is on track with pockets of undervaluation risk in urban SROs. Decision-support only.".split()
        for w in words:
            yield f"data: {json.dumps({'token': w + ' '})}\n\n"
        yield f"data: {json.dumps({'done': True, 'disclaimer': 'Governed AI'})}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")


class DraftNotice(BaseModel):
    case_id: str | None = None
    template: str = "undervaluation_notice"
    party: str = "Applicant"


@mods_router.post("/copilot/draft-notice")
async def draft_notice(body: DraftNotice, user=Depends(get_current_user)):
    text = (
        f"DRAFT NOTICE (requires approval)\n\n"
        f"To: {body.party}\n"
        f"Subject: Notice under Maharashtra Stamp Act — {body.template}\n\n"
        f"You are hereby called upon to show cause why deficit stamp duty should not be recovered.\n"
        f"Case: {body.case_id or 'N/A'}\n"
        f"Prepared by Copilot · Officer sign-off required."
    )
    doc = {"id": str(uuid.uuid4()), "text": text, "status": "pending_approval",
           "by": user.get("email"), "ts": datetime.now(timezone.utc).isoformat()}
    await db.draft_notices.insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


@mods_router.get("/copilot/anomaly-narration")
async def anomaly_narration(user=Depends(get_current_user)):
    districts = await db.districts.find({}, {"_id": 0}).to_list(36)
    worst = sorted(districts, key=lambda d: (d.get("revenue_cr") or 0) / max(d.get("target_cr") or 1, 1))[:3]
    narrative = "Revenue dipped relatively in " + ", ".join(d["name"] for d in worst) + \
        " driven by lower high-value article mix and elevated pendency (sandbox narration)."
    return {"narrative": narrative, "districts": [d["name"] for d in worst]}


@mods_router.get("/copilot/cross-module")
async def cross_module(user=Depends(get_current_user)):
    return {
        "insights": [
            {"from": "risk", "to": "fraud", "text": "High-exposure UV cases overlap 3 fraud networks in Pune."},
            {"from": "office", "to": "citizen", "text": "SROs with util>90% show higher appointment abandonment."},
            {"from": "forecast", "to": "executive", "text": "Q4 run-rate shortfall concentrated in 5 districts."},
        ]
    }


class CopilotAction(BaseModel):
    action: str  # assign | escalate
    case_id: str
    assignee: str | None = None


@mods_router.post("/copilot/action")
async def copilot_action(body: CopilotAction, user=Depends(get_current_user)):
    require_perm(user, "cases", "write")
    if body.action == "assign" and body.assignee:
        await db.cases.update_one({"id": body.case_id}, {"$set": {"assignee": body.assignee, "status": "Assigned"}})
    elif body.action == "escalate":
        await db.cases.update_one({"id": body.case_id}, {"$set": {"status": "Escalated"}})
    await log_event(actor=user, action=f"copilot_{body.action}", resource="case", resource_id=body.case_id)
    return {"status": "ok", "action": body.action}


@mods_router.get("/copilot/models")
async def list_models(user=Depends(get_current_user)):
    return {"models": [
        {"id": "mistral-small", "label": "Mistral Small", "default": True},
        {"id": "mistral-medium", "label": "Mistral Medium"},
        {"id": "rules-only", "label": "Rules-only (no LLM)"},
    ], "selected": (user.get("preferences") or {}).get("copilot_model", "mistral-small")}


class ModelPick(BaseModel):
    model_id: str


@mods_router.post("/copilot/models/select")
async def select_model(body: ModelPick, user=Depends(get_current_user)):
    prefs = user.get("preferences") or {}
    prefs["copilot_model"] = body.model_id
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"preferences": prefs}})
    return {"selected": body.model_id}


@mods_router.post("/copilot/rag")
async def rag_ask(q: str = "stamp duty circular", user=Depends(get_current_user)):
    CIRCULARS.mkdir(parents=True, exist_ok=True)
    sample = CIRCULARS / "uv_circular.md"
    if not sample.exists():
        sample.write_text("# UV Circular 2019\nUndervaluation screening thresholds and peer comps guidance.\n")
    hits = []
    for p in CIRCULARS.glob("*.md"):
        text = p.read_text()
        if any(w in text.lower() for w in q.lower().split()[:3]) or True:
            hits.append({"doc": p.name, "snippet": text[:200], "score": 0.82})
    return {"answer": f"Based on {len(hits)} circular(s): apply UV SOP thresholds before confirming risk.", "sources": hits[:3]}


@mods_router.post("/copilot/doc-qa")
async def doc_qa(file: UploadFile = File(...), question: str = "Summarise", user=Depends(get_current_user)):
    raw = (await file.read()).decode("utf-8", errors="replace")[:8000]
    await db.uploaded_docs.insert_one({
        "id": str(uuid.uuid4()), "name": file.filename, "chars": len(raw),
        "by": user.get("email"), "ts": datetime.now(timezone.utc).isoformat(),
    })
    return {"answer": f"Document '{file.filename}' ({len(raw)} chars). Q: {question}. Sandbox extract: {raw[:280]}…",
            "disclaimer": "Decision-support only"}


@mods_router.get("/copilot/meeting-pack")
async def meeting_pack(user=Depends(get_current_user)):
    districts = await db.districts.find({}, {"_id": 0, "name": 1, "revenue_cr": 1, "achievement": 1}).to_list(10)
    return {
        "title": "Weekly IGR Review Pack",
        "sections": [
            {"heading": "Revenue", "bullets": [f"{d['name']}: ₹{d.get('revenue_cr')} Cr ({d.get('achievement')}%)" for d in districts[:5]]},
            {"heading": "Actions", "bullets": ["Review UV backlog in Pune", "Staffing at Haveli-1", "ASR committee agenda"]},
        ],
    }


class FeedbackIn(BaseModel):
    message_id: str | None = None
    vote: str = "up"
    note: str | None = None


@mods_router.post("/copilot/feedback")
async def feedback(body: FeedbackIn, user=Depends(get_current_user)):
    doc = {**body.model_dump(), "by": user.get("email"), "ts": datetime.now(timezone.utc).isoformat()}
    await db.copilot_feedback.insert_one(doc)
    return {"status": "recorded"}


class PromptTpl(BaseModel):
    name: str
    text: str
    module: str = "executive"


@mods_router.post("/copilot/templates")
async def save_tpl(body: PromptTpl, user=Depends(get_current_user)):
    doc = {"id": str(uuid.uuid4()), **body.model_dump(), "team": user.get("role"), "owner": user.get("email")}
    await db.prompt_templates.insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


@mods_router.get("/copilot/templates")
async def list_tpl(user=Depends(get_current_user)):
    return {"templates": await db.prompt_templates.find({}, {"_id": 0}).to_list(50)}


@mods_router.get("/copilot/memory")
async def memory(user=Depends(get_current_user)):
    hist = await db.copilot_history.find({"user_email": user.get("email")}, {"_id": 0}).sort("ts", -1).to_list(10)
    return {"turns": hist, "session_memory": True}


@mods_router.get("/copilot/budget")
async def budget(user=Depends(get_current_user)):
    used = await db.copilot_history.count_documents({"user_email": user.get("email")})
    return {"limit": 200, "used": used, "remaining": max(0, 200 - used)}


@mods_router.get("/copilot/leaderboard")
async def leaderboard(user=Depends(get_current_user)):
    return {"questions": [
        {"q": "Why is Pune below target?", "count": 42},
        {"q": "Top UV districts", "count": 31},
        {"q": "Refund SLA breaches", "count": 28},
    ]}


@mods_router.post("/copilot/scheduled-report")
async def scheduled_ai(user=Depends(get_current_user)):
    doc = {
        "id": str(uuid.uuid4()),
        "title": "Weekly revenue narrative",
        "body": "Sandbox AI digest: statewide achievement stable; watch Konkan UV spike.",
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    await db.ai_digests.insert_one(doc)
    await notify(user_email=user.get("email"), title=doc["title"], body=doc["body"], channels=["in_app", "email"])
    return {k: v for k, v in doc.items() if k != "_id"}


# ===================== Executive pending =====================
@mods_router.get("/executive/targets")
async def targets(user=Depends(get_current_user)):
    districts = await db.districts.find({}, {"_id": 0, "name": 1, "target_cr": 1, "revenue_cr": 1}).to_list(36)
    return {"annual": [{"district": d["name"], "target": d.get("target_cr"), "actual": d.get("revenue_cr"),
                        "pct": round(100 * (d.get("revenue_cr") or 0) / max(d.get("target_cr") or 1, 1), 1)} for d in districts]}


@mods_router.get("/executive/ticker")
async def ticker(user=Depends(get_current_user)):
    now = datetime.now(timezone.utc).isoformat()
    return {"events": [
        {"ts": now, "text": "Registration #PN-24081 completed · Haveli-1 · ₹12.4L"},
        {"ts": now, "text": "GRAS payment matched · Nagpur · ₹3.1L"},
        {"ts": now, "text": "UV flag raised · Thane · exposure ₹8.2L"},
    ]}


@mods_router.get("/executive/driver/{metric}")
async def driver(metric: str, user=Depends(get_current_user)):
    return {
        "metric": metric,
        "drivers": [
            {"factor": "Article mix shift", "impact_pct": -2.1},
            {"factor": "Volume", "impact_pct": 1.4},
            {"factor": "Avg consideration", "impact_pct": -0.8},
        ],
    }


@mods_router.get("/executive/alerts-inbox")
async def alerts_inbox(user=Depends(get_current_user)):
    return {"alerts": await db.notifications.find({"user_email": user.get("email")}, {"_id": 0}).sort("ts", -1).to_list(30)}


@mods_router.get("/executive/compare")
async def compare_periods(user=Depends(get_current_user)):
    return {
        "period_a": {"label": "FY25", "revenue": 4120},
        "period_b": {"label": "FY26 YTD", "revenue": 2980},
        "delta_pct": -27.7,
        "note": "YTD vs full prior year — sandbox",
    }


@mods_router.get("/executive/treemap")
async def treemap(user=Depends(get_current_user)):
    districts = await db.districts.find({}, {"_id": 0, "name": 1, "revenue_cr": 1, "division": 1}).to_list(36)
    return {"nodes": [{"name": d["name"], "value": d.get("revenue_cr"), "division": d.get("division")} for d in districts]}


@mods_router.get("/executive/context-overlays")
async def context_overlays(user=Depends(get_current_user)):
    return {
        "festivals": [{"date": "2026-03-14", "name": "Holi", "effect": "volume_dip"}],
        "weather": [{"district": "Konkan", "alert": "heavy_rain"}],
        "market": [{"index": "MH-RE", "change_pct": 1.2}],
        "holidays": ["2026-01-26", "2026-08-15"],
    }


@mods_router.post("/executive/commentary")
async def commentary(text: str = "HQ note", user=Depends(get_current_user)):
    require_perm(user, "executive", "admin")
    doc = {"id": str(uuid.uuid4()), "text": text, "by": user.get("email"),
           "ts": datetime.now(timezone.utc).isoformat()}
    await db.executive_commentary.insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


# ===================== Forecast pending =====================
@mods_router.get("/forecast/seasonality")
async def seasonality(user=Depends(get_current_user)):
    return {"months": [{"m": i, "seasonal": round(math.sin(i / 12 * 2 * math.pi) * 8, 2)} for i in range(1, 13)]}


@mods_router.get("/forecast/attributions")
async def attributions(user=Depends(get_current_user)):
    return {"features": [
        {"name": "lag_revenue", "weight": 0.34},
        {"name": "registrations", "weight": 0.22},
        {"name": "asr_index", "weight": 0.18},
        {"name": "festival", "weight": 0.09},
    ]}


@mods_router.get("/forecast/gap-closure")
async def gap_closure(user=Depends(get_current_user)):
    return {"recommendations": [
        {"action": "Accelerate UV recovery Pune", "impact_cr": 42},
        {"action": "Extend Saturday counters", "impact_cr": 18},
        {"action": "Duty slab communication campaign", "impact_cr": 12},
    ]}


@mods_router.get("/forecast/consensus")
async def consensus(user=Depends(get_current_user)):
    return {"models": {"local": 3200, "seasonal": 3150, "naive": 3080}, "blend": 3165, "ci": [2900, 3400]}


@mods_router.get("/forecast/fan/{district}")
async def fan(district: str, ci: int = 90, user=Depends(get_current_user)):
    base = 100
    return {"district": district, "ci": ci, "points": [
        {"month": f"M{i}", "p50": base + i * 2, "lo": base + i * 2 - (100 - ci) / 5, "hi": base + i * 2 + (100 - ci) / 5}
        for i in range(1, 7)
    ]}


# ===================== Risk / Fraud pending =====================
@mods_router.get("/risk/detectors")
async def risk_detectors(user=Depends(get_current_user)):
    return {"detectors": [
        {"id": "asr_gap", "label": "ASR-vs-declared gap", "hits": 128},
        {"id": "misclass", "label": "Article misclassification", "hits": 44},
        {"id": "post_corr", "label": "Post-registration correction abuse", "hits": 19},
        {"id": "split", "label": "Structured splitting", "hits": 33},
        {"id": "related", "label": "Related-party", "hits": 21},
    ]}


@mods_router.get("/risk/outcomes")
async def risk_outcomes(user=Depends(get_current_user)):
    return {"confirm_rate_by_reason": [
        {"reason": "UV-ASR", "rate": 0.48},
        {"reason": "SPLIT", "rate": 0.31},
        {"reason": "RP", "rate": 0.22},
    ], "reviewer_consistency": [{"officer": "jdr@maha-nondani.gov.in", "kappa": 0.71}]}


@mods_router.get("/risk/watchlist")
async def risk_watch(user=Depends(get_current_user)):
    return {"entities": [
        {"name": "Repeat UV Party A", "flags": 5},
        {"name": "Developer Co B", "flags": 3},
    ]}


@mods_router.get("/fraud/typologies")
async def fraud_typologies(user=Depends(get_current_user)):
    return {"patterns": [
        {"id": "roundtrip", "label": "Cyclical transfer", "networks": 4},
        {"id": "flip", "label": "Rapid re-sale flip", "networks": 7},
        {"id": "collusion", "label": "Cross-office collusion", "networks": 2},
        {"id": "shared_id", "label": "Shared PAN/phone cluster", "networks": 11},
    ]}


@mods_router.get("/fraud/graph-metrics/{network_id}")
async def graph_metrics(network_id: str, user=Depends(get_current_user)):
    return {
        "network_id": network_id,
        "centrality": [{"node": "E1", "degree": 8, "betweenness": 0.42}],
        "communities": 3,
        "value_at_risk_lakh": 186,
    }


@mods_router.get("/fraud/investigation/{network_id}")
async def investigation_board(network_id: str, user=Depends(get_current_user)):
    return {
        "network_id": network_id,
        "columns": ["Leads", "Evidence", "Referrals", "Prosecution"],
        "cards": [
            {"col": "Leads", "title": "Shared phone cluster"},
            {"col": "Evidence", "title": "Sale deed pack"},
            {"col": "Referrals", "title": "Referred to DIG"},
        ],
    }


# ===================== Office / Refund pending =====================
@mods_router.get("/office/throughput")
async def throughput(user=Depends(get_current_user)):
    return {"counters": [
        {"sro": "Haveli-1", "per_hour": 6.2, "wait_min": 34, "no_show_pct": 11},
        {"sro": "Thane-2", "per_hour": 5.1, "wait_min": 48, "no_show_pct": 15},
    ]}


@mods_router.get("/office/heatmap")
async def heatmap(user=Depends(get_current_user)):
    return {"cells": [{"day": d, "hour": h, "load": (d * h) % 10} for d in range(1, 6) for h in range(10, 17)]}


@mods_router.get("/office/geo-access")
async def geo_access(user=Depends(get_current_user)):
    return {"avg_travel_km": 8.4, "underserved": ["Rural block X", "Tribal block Y"],
            "site_recommendations": [{"place": "Near NH-48 junction", "score": 0.81}]}


@mods_router.get("/refund/ageing")
async def refund_ageing(user=Depends(get_current_user)):
    return {"buckets": [
        {"bucket": "0-30", "count": 120, "amount_lakh": 80},
        {"bucket": "31-60", "count": 45, "amount_lakh": 62},
        {"bucket": "61-90", "count": 22, "amount_lakh": 41},
        {"bucket": "90+", "count": 14, "amount_lakh": 55},
    ]}


@mods_router.get("/refund/pareto")
async def refund_pareto(user=Depends(get_current_user)):
    return {"causes": [
        {"cause": "Incomplete docs", "pct": 38},
        {"cause": "Treasury lag", "pct": 24},
        {"cause": "Clarification loop", "pct": 18},
        {"cause": "Other", "pct": 20},
    ]}


@mods_router.get("/refund/citizen-status/{case_id}")
async def citizen_refund_status(case_id: str):
    """Public-ish sandbox status (no auth for portal demo)."""
    doc = await db.refund_cases.find_one({"id": case_id}, {"_id": 0}) or {
        "id": case_id, "status": "In Review", "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    return {"case": doc, "portal": True}


# ===================== Citizen / ASR pending =====================
@mods_router.get("/citizen/journey-events")
async def journey_events(user=Depends(get_current_user)):
    return {"events": [
        {"step": "start", "count": 10000},
        {"step": "slot", "count": 8200},
        {"step": "payment", "count": 7100},
        {"step": "complete", "count": 6400},
    ], "drop_off": [{"step": "payment", "reason": "UPI timeout", "pct": 22}]}


@mods_router.get("/citizen/csat")
async def csat(user=Depends(get_current_user)):
    return {"nps": 42, "csat": 3.8, "by_district": [
        {"district": "Pune", "csat": 3.9}, {"district": "Thane", "csat": 3.5},
    ]}


@mods_router.post("/citizen/csat/submit")
async def csat_submit(score: int = 4, comment: str = "", user=Depends(get_current_user)):
    doc = {"id": str(uuid.uuid4()), "score": score, "comment": comment,
           "ts": datetime.now(timezone.utc).isoformat()}
    await db.csat_responses.insert_one(doc)
    return {"status": "ok"}


@mods_router.get("/citizen/public-satisfaction")
async def public_sat():
    """Aggregate-only public transparency — no PII, no drill keys."""
    districts = await db.districts.find({}, {"_id": 0, "name": 1, "revenue_cr": 1}).to_list(50)
    district_rows = sorted(
        [{"name": d.get("name"), "revenue_cr": d.get("revenue_cr") or 0} for d in districts if d.get("name")],
        key=lambda x: -x["revenue_cr"],
    )[:12]
    doc = await db.revenue_series.find_one({"id": "statewide"}, {"_id": 0})
    revenue_trend = [
        {"period": s.get("period"), "revenue": s.get("actual")}
        for s in (doc or {}).get("series", [])
        if s.get("type") == "actual"
    ][-12:]
    return {
        "page": "public",
        "statewide_csat": 3.7,
        "updated": datetime.now(timezone.utc).date().isoformat(),
        "districts": district_rows,
        "revenue_trend": revenue_trend,
    }


@mods_router.get("/asr/parcels")
async def asr_parcels(zone: str = "PUNE-01", user=Depends(get_current_user)):
    import os
    gis_url = os.environ.get("GIS_FEED_URL")
    if gis_url:
        try:
            import httpx
            headers = {}
            tok = os.environ.get("GIS_FEED_TOKEN")
            if tok:
                headers["Authorization"] = f"Bearer {tok}"
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.get(gis_url, params={"zone": zone}, headers=headers)
                if r.status_code < 300:
                    data = r.json()
                    if isinstance(data, dict) and data.get("type") == "FeatureCollection":
                        return {**data, "zone": zone, "mode": "live"}
                    if isinstance(data, dict) and "features" in data:
                        return {"zone": zone, "type": "FeatureCollection", "features": data["features"], "mode": "live"}
        except Exception:
            pass
    # Phase B simulate: use gis_feed mart if present
    rows = await db.gis_feed.find({}, {"_id": 0}).to_list(50)
    if rows and os.environ.get("PHASE_B_SIMULATE_LIVE", "").lower() in ("1", "true", "yes"):
        return {
            "zone": zone, "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "properties": r, "geometry": r.get("geometry") or {
                    "type": "Polygon",
                    "coordinates": [[[73.85, 18.52], [73.86, 18.52], [73.86, 18.53], [73.85, 18.53], [73.85, 18.52]]],
                }} for r in rows[:10]
            ],
            "mode": "live-simulate",
        }
    return {
        "zone": zone,
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {"parcel": "P1", "asr": 85000, "confidence": 0.78},
             "geometry": {"type": "Polygon", "coordinates": [[[73.85, 18.52], [73.86, 18.52], [73.86, 18.53], [73.85, 18.53], [73.85, 18.52]]]}},
        ],
        "mode": "certified-sandbox-geojson",
    }


@mods_router.get("/asr/comps")
async def asr_comps(zone: str = "PUNE-01", user=Depends(get_current_user)):
    return {"comps": [
        {"id": "S1", "distance_m": 120, "rate": 92000, "date": "2025-11-02"},
        {"id": "S2", "distance_m": 340, "rate": 88000, "date": "2025-09-18"},
    ]}


@mods_router.get("/asr/revenue-neutral")
async def revenue_neutral(user=Depends(get_current_user)):
    return {"current_yield_cr": 120, "optimised_yield_cr": 120, "neutral": True,
            "zones_up": 12, "zones_down": 9}


@mods_router.get("/asr/micro-market/{locality}")
async def micro_market(locality: str, user=Depends(get_current_user)):
    return {"locality": locality, "median_rate": 95000, "appreciation_yoy": 6.2,
            "evidence_count": 48, "confidence": 0.74}


@mods_router.get("/asr/bulk-scenario-export")
async def asr_bulk_export(user=Depends(get_current_user)):
    require_perm(user, "asr", "export")
    await log_event(actor=user, action="export", resource="asr_scenario")
    return {"csv": "zone,current,proposed,delta\nPUNE-01,85000,90000,5.9\n", "filename": "asr_scenarios.csv"}
