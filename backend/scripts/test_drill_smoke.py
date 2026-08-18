#!/usr/bin/env python3
"""Smoke: Command Centre metric-aware drill ladder."""
import httpx
import sys

BASE = "http://127.0.0.1:18000"


def login():
    r = httpx.post(f"{BASE}/api/auth/login", json={
        "email": "admin@maha-nondani.gov.in", "password": "Admin@1221",
    }, timeout=30).json()
    if r.get("mfa_required"):
        r = httpx.post(f"{BASE}/api/admin/auth/mfa/verify", json={
            "mfa_token": r["mfa_token"], "code": "123456",
        }, timeout=30).json()
    assert r.get("token"), r
    return {"Authorization": f"Bearer {r['token']}"}


def main():
    h = login()
    state = httpx.get(f"{BASE}/api/executive/drill/state/Maharashtra", params={"metric": "REV-06", "fy": "2025-26"}, headers=h, timeout=30)
    assert state.status_code == 200, state.text
    body = state.json()
    assert body["next_level"] == "division", body.get("next_level")
    assert body.get("kpis", {}).get("net_revenue_cr") is not None
    assert body.get("breakdown"), body
    div = body["breakdown"][0]["division"]
    d1 = httpx.get(f"{BASE}/api/executive/drill/division/{div}", params={"metric": "PEN-01"}, headers=h, timeout=30).json()
    assert d1["next_level"] == "district"
    assert d1["breakdown"]
    dist = d1["breakdown"][0]["name"]
    d2 = httpx.get(f"{BASE}/api/executive/drill/district/{dist}", headers=h, timeout=30).json()
    assert d2["next_level"] == "sro"
    pie = httpx.get(f"{BASE}/api/executive/drill/state/Maharashtra", params={"article": "Sale Deed"}, headers=h, timeout=30).json()
    assert pie.get("article_mix")
    print("drill-smoke PASS", "division", div, "district", dist)
    return 0


if __name__ == "__main__":
    sys.exit(main())
