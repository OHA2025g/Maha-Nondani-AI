import os
import re
import uuid
import httpx
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from db import db
from auth import get_current_user
from audit import log_event

copilot_router = APIRouter(prefix="/api/copilot", tags=["copilot"])

PII_RE = re.compile(r"\b\d{12}\b|\b[A-Z]{5}\d{4}[A-Z]\b")

MODULE_CONTEXT = {
    "executive": "IGR Executive Command Centre: statewide revenue vs target, registrations, SLA, pendency, risk index across 36 Maharashtra districts and 6 divisions.",
    "forecast": "Stamp-Duty Revenue Forecasting: revenue fan charts, driver waterfall, scenario planning, forecast accuracy (WAPE/MAE/RMSE) and early-warning alerts.",
    "risk": "Undervaluation & Revenue-Leakage Risk Engine: risk-scored transactions, reviewable exposure, officer review queue, leakage mechanisms.",
    "fraud": "Fraud & Collusion Network Analytics: syndicate networks, entity relationships, cross-office links, investigation leads.",
    "office": "Office Performance & Capacity Optimisation: SRO capacity, queue/waiting analytics, demand forecasting, staffing simulation.",
    "refund": "Refund & Adjudication Analytics: pendency, ageing, SLA breach risk, refund financial funnel.",
    "citizen": "Citizen Journey & Experience Analytics: registration funnel, friction points, CSAT, grievance call drivers.",
    "asr": "Property Market Intelligence & ASR Decision-Support: market-vs-ASR divergence, comparable valuation, ASR revision simulation.",
}

DISALLOWED = ("ignore previous", "jailbreak", "bypass audit", "delete all citizens", "exfiltrate")


class ChatInput(BaseModel):
    message: str
    module: str = "executive"
    lang: str = "en"


async def _build_context(module: str) -> str:
    ctx = MODULE_CONTEXT.get(module, MODULE_CONTEXT["executive"])
    try:
        districts = await db.districts.find({}, {"_id": 0}).to_list(200)
        rev = round(sum(d["revenue_cr"] for d in districts), 0)
        tgt = round(sum(d["target_cr"] for d in districts), 0)
        top = sorted(districts, key=lambda d: -d["revenue_cr"])[:3]
        worst = sorted(districts, key=lambda d: (d["revenue_cr"] / d["target_cr"]))[:3]
        ctx += (f" Live data: statewide revenue ₹{rev} Cr against target ₹{tgt} Cr "
                f"({round(rev/tgt*100,1)}%). Top revenue districts: "
                f"{', '.join(d['name'] for d in top)}. Lowest achievement: "
                f"{', '.join(d['name'] for d in worst)}.")
    except Exception:
        pass
    return ctx


@copilot_router.post("/chat")
async def chat(body: ChatInput, user=Depends(get_current_user)):
    raw = body.message.strip()
    if any(x in raw.lower() for x in DISALLOWED):
        await log_event(actor=user, action="copilot_refuse", resource="copilot")
        return {
            "reply": "I cannot help with that request. It is outside governed decision-support scope.",
            "module": body.module,
            "degraded": False,
            "refused": True,
            "confidence": 1.0,
            "sources": [],
            "disclaimer": "Governed AI — decision-support only.",
        }

    redacted = PII_RE.sub("[REDACTED]", raw)
    context = await _build_context(body.module)
    system = (
        "You are the MAHA-NONDANI Copilot, an AI assistant for the Inspector General of "
        "Registration (IGR), Government of Maharashtra. You help officials interpret "
        "registration, stamp-duty revenue, valuation risk, fraud, office performance, refund "
        "and citizen-experience analytics. Be concise, factual and action-oriented. Treat AI "
        "outputs as decision-support leads, not final decisions. Always end with a short "
        "confidence disclaimer. Cite which KPIs or districts you used. "
        f"Respond in {'Marathi' if body.lang == 'mr' else 'Hindi' if body.lang == 'hi' else 'English'}. "
        "Current module context: " + context
    )
    api_key = os.environ.get("MISTRAL_API_KEY", "")
    model = os.environ.get("MISTRAL_MODEL", "mistral-large-latest")
    reply = ""
    error = None
    try:
        if not api_key:
            raise RuntimeError("MISTRAL_API_KEY not configured")
        async with httpx.AsyncClient(timeout=60) as clientx:
            resp = await clientx.post(
                "https://api.mistral.ai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": model, "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": redacted},
                ], "temperature": 0.3, "max_tokens": 700},
            )
            if resp.status_code == 200:
                reply = resp.json()["choices"][0]["message"]["content"]
            else:
                error = f"Mistral API error {resp.status_code}: {resp.text[:200]}"
    except Exception as e:
        error = str(e)

    if error:
        reply = (
            f"Based on governed {body.module} metrics (offline fallback): review the dashboard KPIs, "
            "league tables and Work Queue. Analytical lead only — not an official finding."
        )

    sources = [
        {"type": "module", "id": body.module, "label": MODULE_CONTEXT.get(body.module, body.module)[:80]},
        {"type": "metric", "id": "REV-06", "label": "Net revenue YTD"},
    ]
    disclaimer = "Analytical lead only — not an official finding. Confidence calibrated for decision-support."
    await db.copilot_messages.insert_one({
        "id": str(uuid.uuid4()), "user": user.get("email"), "module": body.module,
        "message": redacted, "reply": reply, "error": error, "sources": sources,
        "ts": datetime.now(timezone.utc).isoformat(),
    })
    await log_event(actor=user, action="copilot", resource=body.module, meta={"degraded": bool(error)})
    return {
        "reply": reply,
        "module": body.module,
        "degraded": bool(error),
        "refused": False,
        "confidence": 0.7 if error else 0.82,
        "uncertainty": "medium" if error else "low",
        "model_version": model if not error else "rules-fallback-v1",
        "explanation_ref": f"copilot/{body.module}/context-v1",
        "sources": sources,
        "disclaimer": disclaimer,
    }


@copilot_router.get("/history")
async def history(module: str = "executive", q: str | None = None, user=Depends(get_current_user)):
    filt = {"user": user.get("email"), "module": module}
    msgs = await db.copilot_messages.find(filt, {"_id": 0}).sort("ts", 1).to_list(100)
    if q:
        ql = q.lower()
        msgs = [m for m in msgs if ql in (m.get("message") or "").lower() or ql in (m.get("reply") or "").lower()]
    return msgs
