#!/usr/bin/env python3
"""Smoke: freeze control totals and assert certify match for HQ + modules."""
import httpx
import sys

BASE = "http://127.0.0.1:8000"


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
    root = httpx.get(f"{BASE}/api/", headers=h, timeout=30).json()
    print("version", root.get("version"))
    fr = httpx.post(f"{BASE}/api/certify/freeze", headers=h, timeout=120)
    print("freeze", fr.status_code, fr.json().get("status"))
    assert fr.status_code == 200
    st = httpx.get(f"{BASE}/api/certify/status", headers=h, timeout=60).json()
    print("status", st["reconcile"]["status"], "checked", st["reconcile"]["checked"])
    assert st["reconcile"]["status"] == "match", st["reconcile"]
    for mid in ("executive", "forecast", "risk", "fraud", "office", "citizen", "asr"):
        r = httpx.post(f"{BASE}/api/certify/reconcile?module={mid}", headers=h, timeout=60).json()
        print("module", mid, r["reconcile"]["status"])
        assert r["reconcile"]["status"] == "match", (mid, r["reconcile"])
    for wid in range(1, 16):
        w = httpx.get(f"{BASE}/api/certify/workspaces/{wid}", headers=h, timeout=60).json()
        print("workspace", wid, w["certify"]["status"], f"{w['certify']['matched']}/{w['certify']['total']}")
        assert w["certify"]["status"] == "match", wid
    for cid in ("isarita", "gras", "easr", "gis", "crm", "court", "mca", "land"):
        sr = httpx.post(f"{BASE}/api/ingest/connectors/{cid}/sync", headers=h, timeout=60)
        assert sr.status_code == 200, (cid, sr.text)
        assert sr.json().get("status") in ("certified-sandbox", "live", "live-candidate"), cid
    integ = httpx.get(f"{BASE}/api/pending/integrations/health", headers=h, timeout=30).json()
    print("integrations", integ.get("integrations"))
    for key, val in (integ.get("integrations") or {}).items():
        assert val in ("certified-sandbox", "live", "sandbox"), (key, val)
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
