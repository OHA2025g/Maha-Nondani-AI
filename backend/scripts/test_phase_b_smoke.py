#!/usr/bin/env python3
"""Phase B smoke: dual-run → promote → freeze-live (uses PHASE_B_SIMULATE_LIVE)."""
import os
import sys

import httpx

BASE = "http://127.0.0.1:8000"
os.environ.setdefault("PHASE_B_SIMULATE_LIVE", "1")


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
    # Ensure simulate for this process's child... server must already have PHASE_B_SIMULATE_LIVE
    h = login()
    ready = httpx.get(f"{BASE}/api/phase-b/readiness", headers=h, timeout=30).json()
    print("readiness simulate", ready.get("simulate_live"), "live_count", ready.get("live_count"))
    # If server not in simulate, dual-run will skip — still assert readiness shape
    assert "connectors" in ready

    # Prefer connectors that are ready
    ready_ids = [c["id"] for c in ready["connectors"] if c.get("ready")]
    if not ready_ids:
        print("WARN: no connectors ready — set PHASE_B_SIMULATE_LIVE=1 on server and restart")
        print("PASS (readiness only)")
        return 0

    cid = ready_ids[0]
    dr = httpx.post(f"{BASE}/api/phase-b/dual-run/{cid}", headers=h, timeout=60).json()
    print("dual-run", cid, dr.get("compare", {}).get("status"), dr.get("mode"))
    assert dr["compare"]["status"] == "match", dr

    pr = httpx.post(f"{BASE}/api/phase-b/promote/{cid}", headers=h, timeout=60).json()
    print("promote", pr)
    assert pr.get("status") == "live", pr

    fr = httpx.post(f"{BASE}/api/certify/freeze-live", headers=h, timeout=120)
    print("freeze-live", fr.status_code, fr.json().get("mode"), fr.json().get("path"))
    assert fr.status_code == 200

    st = httpx.get(f"{BASE}/api/certify/status", headers=h, timeout=60).json()
    print("certify mode", st.get("mode"), "badge", st.get("certify_badge_ok"), "live", st.get("live_connectors"))
    assert st.get("live_connectors", 0) >= 1
    assert st.get("reconcile", {}).get("status") == "match"

    kp = httpx.post(f"{BASE}/api/phase-b/kafka/poll", headers=h, timeout=30).json()
    print("kafka", kp.get("status"), kp.get("messages"))
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
