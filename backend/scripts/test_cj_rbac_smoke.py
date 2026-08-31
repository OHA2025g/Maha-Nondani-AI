#!/usr/bin/env python3
"""Live JWT RBAC for Citizen Journey APIs — HQ OK on foreign district; JDR/SRO → 403."""
from __future__ import annotations

import os
import sys

import httpx

BASE = os.environ.get("MIS_SMOKE_BASE", os.environ.get("E2E_API_URL", "http://127.0.0.1:18000"))

ACCOUNTS = {
    "hq": ("admin@maha-nondani.gov.in", "Admin@1221"),
    "dig": ("dig@maha-nondani.gov.in", "Dig@123"),
    "jdr": ("jdr@maha-nondani.gov.in", "Jdr@123"),
    "sro": ("sro@maha-nondani.gov.in", "Sro@123"),
}


def login(role: str) -> dict:
    email, password = ACCOUNTS[role]
    r = httpx.post(f"{BASE}/api/auth/login", json={"email": email, "password": password}, timeout=30)
    r.raise_for_status()
    body = r.json()
    if body.get("mfa_required"):
        body = httpx.post(
            f"{BASE}/api/admin/auth/mfa/verify",
            json={"mfa_token": body["mfa_token"], "code": "123456"},
            timeout=30,
        ).json()
    token = body.get("token")
    assert token, body
    return {"Authorization": f"Bearer {token}"}


def detail_code(resp: httpx.Response) -> str:
    try:
        payload = resp.json()
    except Exception:
        return ""
    detail = payload.get("detail") if isinstance(payload, dict) else payload
    if isinstance(detail, dict):
        return str(detail.get("code") or "")
    return ""


def cj_summary(headers: dict, **params) -> httpx.Response:
    return httpx.get(
        f"{BASE}/api/citizen-journey/kpis/CJ-KPI-002/summary",
        params={"fy": "2025-26", **params},
        headers=headers,
        timeout=30,
    )


def main() -> int:
    hq = login("hq")
    ok = cj_summary(hq, district="Nagpur")
    assert ok.status_code == 200, ok.text
    assert ok.json().get("value") is not None

    dig = login("dig")
    dig_home = cj_summary(dig)
    assert dig_home.status_code == 200, dig_home.text
    dig_deny = cj_summary(dig, division="Nagpur")
    assert dig_deny.status_code == 403, dig_deny.text
    assert detail_code(dig_deny) == "unauthorized_scope"

    for role in ("jdr", "sro"):
        h = login(role)
        allowed = cj_summary(h, district="Pune")
        assert allowed.status_code == 200, (role, allowed.text)
        denied = cj_summary(h, district="Nagpur")
        assert denied.status_code == 403, (role, denied.text)
        assert detail_code(denied) == "unauthorized_scope"

    exp_ok = httpx.get(f"{BASE}/api/citizen-journey/experiences/digital", headers=hq, timeout=30)
    assert exp_ok.status_code == 200, exp_ok.text

    exp_deny = httpx.get(
        f"{BASE}/api/citizen-journey/experiences/digital",
        params={"district": "Nagpur"},
        headers=login("jdr"),
        timeout=30,
    )
    assert exp_deny.status_code == 403, exp_deny.text
    assert detail_code(exp_deny) == "unauthorized_scope"

    print("cj-rbac-smoke PASS HQ Nagpur 200 · DIG Nagpur division 403 · JDR/SRO Nagpur 403 Pune 200")
    return 0


if __name__ == "__main__":
    sys.exit(main())
