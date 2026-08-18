#!/usr/bin/env python3
"""Rewrite fixtures/control_totals/pilot_fy26.json from current Mongo marts (HQ admin)."""
import httpx
import sys

BASE = "http://127.0.0.1:8000"


def main():
    r = httpx.post(f"{BASE}/api/auth/login", json={
        "email": "admin@maha-nondani.gov.in", "password": "Admin@1221",
    }, timeout=30).json()
    if r.get("mfa_required"):
        r = httpx.post(f"{BASE}/api/admin/auth/mfa/verify", json={
            "mfa_token": r["mfa_token"], "code": "123456",
        }, timeout=30).json()
    h = {"Authorization": f"Bearer {r['token']}"}
    fr = httpx.post(f"{BASE}/api/certify/freeze", headers=h, timeout=120)
    print(fr.status_code, fr.json())
    return 0 if fr.status_code == 200 else 1


if __name__ == "__main__":
    sys.exit(main())
