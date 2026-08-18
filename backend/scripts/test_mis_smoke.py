#!/usr/bin/env python3
"""Smoke: 32 MIS KPIs + district filter delta + a11y needles."""
import os
import sys
from pathlib import Path

import httpx

BASE = os.environ.get("MIS_SMOKE_BASE", "http://127.0.0.1:18000")

REQUIRED = [
    "REV-08", "REG-11", "REG-12", "REG-13", "REG-14", "REG-15", "REG-16", "REG-17", "REG-18",
    "SRV-03", "SRV-04", "SRV-06", "SRV-10", "SRV-11", "PEN-01", "CAP-02", "CAP-09",
    "RSK-01", "RSK-02", "RSK-04", "RSK-12", "RSK-13", "RSK-14", "RSK-15",
    "PAY-01", "PAY-02", "PAY-04", "PAY-05",
]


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


def flatten(body):
    return [it for sec in body.get("sections") or [] for it in sec.get("items") or []]


def main():
    h = login()
    body = httpx.get(f"{BASE}/api/executive/mis", headers=h, timeout=60).json()
    items = flatten(body)
    assert len(items) >= 32, len(items)
    by_id = {it["id"]: it for it in items}
    for it in items:
        assert it.get("value") is not None, it
    missing = [i for i in REQUIRED if i not in by_id]
    assert not missing, missing
    top10 = (body.get("breakdowns") or {}).get("sro_revenue_top10") or []
    assert len(top10) == 10, len(top10)

    pune = httpx.get(f"{BASE}/api/executive/mis", params={"district": "Pune"}, headers=h, timeout=60).json()
    pune_items = {it["id"]: it["value"] for it in flatten(pune)}
    assert pune_items.get("REV-08") != by_id["REV-08"]["value"], (pune_items.get("REV-08"), by_id["REV-08"]["value"])
    assert pune_items.get("REG-11") != by_id["REG-11"]["value"], (pune_items.get("REG-11"), by_id["REG-11"]["value"])

    root = Path(__file__).resolve().parents[2] / "frontend" / "src"
    for rel, needles in [
        ("pages/MisRegister.js", ["mis-register", "mis-filters"]),
        ("components/MisFilters.js", ["mis-filters"]),
        ("pages/Executive.js", ["KPI Register"]),
    ]:
        text = (root / rel).read_text()
        for n in needles:
            assert n in text, (rel, n)

    print("mis-smoke PASS", "items", len(items), "REV-08", by_id["REV-08"]["value"], "Pune", pune_items.get("REV-08"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
