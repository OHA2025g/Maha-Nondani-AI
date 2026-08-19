#!/usr/bin/env python3
"""Live JWT RBAC: HQ OK on foreign district; DIG/JDR/SRO other-geo → 403."""
from __future__ import annotations

import os
import sys

import httpx

BASE = os.environ.get("MIS_SMOKE_BASE", os.environ.get("E2E_API_URL", "http://127.0.0.1:18000"))

ACCOUNTS = {
    "hq": ("admin@maha-nondani.gov.in", "Admin@1221"),
    "dig": ("dig@maha-nondani.gov.in", "Dig@123"),
    "digNagpur": ("dig.nagpur@maha-nondani.gov.in", "Dig@123"),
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


def summary(headers: dict, **params) -> httpx.Response:
    return httpx.get(f"{BASE}/api/metrics/REV-06/summary", params={"fy": "2025-26", **params}, headers=headers, timeout=30)


def main() -> int:
    hq = login("hq")
    ok = summary(hq, district="Nagpur")
    assert ok.status_code == 200, ok.text
    assert ok.json()["summary"]["value"] is not None

    dig = login("dig")
    home = summary(dig)
    assert home.status_code == 200, home.text
    foreign_div = summary(dig, division="Nagpur")
    assert foreign_div.status_code == 403, foreign_div.text
    assert detail_code(foreign_div) == "unauthorized_scope"
    drill_deny = httpx.get(f"{BASE}/api/executive/drill/division/Nagpur", headers=dig, timeout=30)
    assert drill_deny.status_code == 403, drill_deny.text
    assert detail_code(drill_deny) == "unauthorized_scope"

    nagpur = login("digNagpur")
    nagpur_ok = summary(nagpur, division="Nagpur")
    assert nagpur_ok.status_code == 200, nagpur_ok.text
    nagpur_deny = summary(nagpur, division="Pune")
    assert nagpur_deny.status_code == 403, nagpur_deny.text
    assert detail_code(nagpur_deny) == "unauthorized_scope"
    nagpur_spoof = {**nagpur, "X-Division": "Pune"}
    spoof_deny = summary(nagpur_spoof, division="Pune")
    assert spoof_deny.status_code == 403, spoof_deny.text
    spoof_home = summary(nagpur_spoof, division="Nagpur")
    assert spoof_home.status_code == 200, spoof_home.text

    hq_preview = {**hq, "X-Perspective": "DIG", "X-Division": "Nagpur"}
    preview_ok = summary(hq_preview)
    assert preview_ok.status_code == 200, preview_ok.text
    assert preview_ok.json()["scope"]["division"] == "Nagpur"
    preview_deny = summary(hq_preview, division="Pune")
    assert preview_deny.status_code == 403, preview_deny.text
    assert detail_code(preview_deny) == "unauthorized_scope"

    hq_jdr = {**hq, "X-Perspective": "JDR", "X-District": "Nagpur"}
    jdr_ok = summary(hq_jdr)
    assert jdr_ok.status_code == 200, jdr_ok.text
    assert jdr_ok.json()["scope"]["district"] == "Nagpur"
    jdr_deny = summary(hq_jdr, district="Pune")
    assert jdr_deny.status_code == 403, jdr_deny.text
    assert detail_code(jdr_deny) == "unauthorized_scope"

    hq_sro = {**hq, "X-Perspective": "SRO", "X-District": "Nagpur", "X-Office": "Nagpur SRO 1"}
    sro_ok = summary(hq_sro, district="Nagpur")
    assert sro_ok.status_code == 200, sro_ok.text
    sro_deny = summary(hq_sro, district="Pune")
    assert sro_deny.status_code == 403, sro_deny.text

    jdr_spoof = {**login("jdr"), "X-District": "Nagpur"}
    spoof_jdr = summary(jdr_spoof, district="Nagpur")
    assert spoof_jdr.status_code == 403, spoof_jdr.text

    for role in ("jdr", "sro"):
        h = login(role)
        allowed = summary(h, district="Pune")
        assert allowed.status_code == 200, (role, allowed.text)
        denied = summary(h, district="Nagpur")
        assert denied.status_code == 403, (role, denied.text)
        assert detail_code(denied) == "unauthorized_scope"

    print("rbac-jwt-smoke PASS HQ Nagpur 200 · DIG Nagpur division 403 · JDR/SRO Nagpur 403 Pune 200")
    return 0


if __name__ == "__main__":
    sys.exit(main())
