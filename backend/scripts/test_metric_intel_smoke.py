#!/usr/bin/env python3
"""Smoke: governed metric intelligence APIs."""
import os
import sys

import httpx

BASE = os.environ.get("MIS_SMOKE_BASE", "http://127.0.0.1:18000")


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
    cat = httpx.get(f"{BASE}/api/metrics", headers=h, timeout=30)
    assert cat.status_code == 200, cat.text
    body = cat.json()
    assert body.get("count", 0) >= 80, body.get("count")
    ids = {m["id"] for m in body["metrics"]}
    for mid in ("REV-06", "REG-01", "PEN-01", "RSK-01", "NW-01", "CIT-01", "PAY-01", "SYS-01", "DQA-01"):
        assert mid in ids, mid

    alias = httpx.get(f"{BASE}/api/metrics/net_revenue_cr", headers=h, timeout=30)
    assert alias.status_code == 200, alias.text
    assert alias.json()["canonical_id"] == "REV-06"

    unknown = httpx.get(f"{BASE}/api/metrics/NOT-A-KPI", headers=h, timeout=30)
    assert unknown.status_code == 404, unknown.text

    summ = httpx.get(f"{BASE}/api/metrics/REV-06/summary", params={"fy": "2025-26"}, headers=h, timeout=30)
    assert summ.status_code == 200, summ.text
    sj = summ.json()
    assert sj["summary"]["value"] is not None
    assert sj["metric"]["id"] == "REV-06"

    series = httpx.get(f"{BASE}/api/metrics/REV-08/series", headers=h, timeout=30)
    assert series.status_code == 200, series.text
    geo = httpx.get(f"{BASE}/api/metrics/REG-01/geo", headers=h, timeout=30)
    assert geo.status_code == 200 and geo.json().get("points") is not None, geo.text
    br = httpx.get(f"{BASE}/api/metrics/REV-06/breakdown", headers=h, timeout=30)
    assert br.status_code == 200 and br.json().get("rows"), br.text
    drv = httpx.get(f"{BASE}/api/metrics/RSK-04/drivers", headers=h, timeout=30)
    assert drv.status_code == 200, drv.text
    lin = httpx.get(f"{BASE}/api/metrics/DQA-01/lineage", headers=h, timeout=30)
    assert lin.status_code == 200, lin.text
    rel = httpx.get(f"{BASE}/api/metrics/REV-08/related", headers=h, timeout=30)
    assert rel.status_code == 200 and rel.json().get("related"), rel.text
    nar = httpx.post(f"{BASE}/api/metrics/REV-06/narrative", json={"fy": "2025-26", "geoKey": "Maharashtra"}, headers=h, timeout=30)
    assert nar.status_code == 200 and nar.json().get("reply"), nar.text
    print("metric-intel-smoke PASS", "catalog", body["count"], "REV-06", sj["summary"]["value"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
