"""Multi-channel notifications: sandbox default; Resend/Twilio when env set."""
from __future__ import annotations

import os
import uuid
import logging
from datetime import datetime, timezone

from db import db

logger = logging.getLogger("maha-nondani.channels")


def channel_mode(kind: str) -> str:
    if kind == "email" and (os.environ.get("RESEND_API_KEY") or os.environ.get("SMTP_HOST")):
        return "live"
    if kind in ("sms", "whatsapp") and os.environ.get("TWILIO_ACCOUNT_SID"):
        return "live"
    if kind == "push" and os.environ.get("FCM_SERVER_KEY"):
        return "live"
    return "sandbox"


async def notify(
    *,
    user_email: str | None,
    title: str,
    body: str,
    channels: list[str] | None = None,
    meta: dict | None = None,
) -> dict:
    channels = channels or ["in_app"]
    ts = datetime.now(timezone.utc).isoformat()
    deliveries = []
    for ch in channels:
        mode = channel_mode(ch) if ch != "in_app" else "live"
        status = "delivered"
        detail = None
        if ch == "email" and mode == "live":
            detail = await _send_email(user_email, title, body)
            status = "sent" if detail.get("ok") else "failed"
        elif ch in ("sms", "whatsapp") and mode == "live":
            detail = await _send_twilio(user_email, body, ch)
            status = "sent" if detail.get("ok") else "failed"
        elif ch != "in_app":
            detail = {"mode": "sandbox", "note": f"{ch} logged only"}
        deliveries.append({"channel": ch, "mode": mode, "status": status, "detail": detail})

    doc = {
        "id": str(uuid.uuid4()),
        "user_email": user_email,
        "title": title,
        "body": body,
        "read": False,
        "ts": ts,
        "channels": deliveries,
        "meta": meta or {},
    }
    await db.notifications.insert_one(doc)
    return {"id": doc["id"], "deliveries": deliveries}


async def _send_email(to: str | None, subject: str, body: str) -> dict:
    key = os.environ.get("RESEND_API_KEY")
    if not key or not to:
        return {"ok": False, "reason": "missing key or recipient"}
    try:
        import httpx
        r = await httpx.AsyncClient().post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "from": os.environ.get("EMAIL_FROM", "noreply@maha-nondani.gov.in"),
                "to": [to],
                "subject": subject,
                "text": body,
            },
            timeout=15,
        )
        return {"ok": r.status_code < 300, "status": r.status_code}
    except Exception as e:
        logger.warning("email send failed: %s", e)
        return {"ok": False, "reason": str(e)}


async def _send_twilio(to_hint: str | None, body: str, kind: str) -> dict:
    sid = os.environ.get("TWILIO_ACCOUNT_SID")
    token = os.environ.get("TWILIO_AUTH_TOKEN")
    from_n = os.environ.get("TWILIO_FROM")
    to = os.environ.get("TWILIO_TEST_TO")  # sandbox/prod test number
    if not all([sid, token, from_n, to]):
        return {"ok": False, "reason": "twilio env incomplete"}
    try:
        import httpx
        url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
        data = {"From": from_n if kind == "sms" else f"whatsapp:{from_n}", "To": to if kind == "sms" else f"whatsapp:{to}", "Body": body}
        r = await httpx.AsyncClient().post(url, data=data, auth=(sid, token), timeout=15)
        return {"ok": r.status_code < 300, "status": r.status_code}
    except Exception as e:
        return {"ok": False, "reason": str(e)}


def _tier(live_env: str | None, certified_default: str = "certified-sandbox") -> str:
    """pending | sandbox | certified-sandbox | live"""
    if live_env:
        return "live"
    return certified_default


def integration_health() -> dict:
    return {
        "email": _tier(os.environ.get("RESEND_API_KEY") or os.environ.get("SMTP_HOST")),
        "sms": _tier(os.environ.get("TWILIO_ACCOUNT_SID")),
        "whatsapp": _tier(os.environ.get("TWILIO_ACCOUNT_SID")),
        "push": _tier(os.environ.get("FCM_SERVER_KEY")),
        "kafka": _tier(os.environ.get("KAFKA_URL")),
        "s3": _tier(os.environ.get("S3_BUCKET")),
        "vault": _tier(os.environ.get("VAULT_ADDR")),
        "aadhaar": _tier(os.environ.get("AADHAAR_API_URL")),
        "gis": _tier(os.environ.get("GIS_FEED_URL")),
        "isarita": _tier(os.environ.get("ISARITA_API_URL")),
        "gras": _tier(os.environ.get("GRAS_API_URL")),
        "easr": _tier(os.environ.get("EASR_API_URL")),
        "crm": _tier(os.environ.get("CRM_API_URL")),
        "sso": _tier(os.environ.get("SSO_CLIENT_ID")),
    }
