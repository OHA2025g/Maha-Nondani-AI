"""Phase A certification: control-total reconcile + executive workspaces."""
from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from db import db
from auth import get_current_user
from rbac import (
    require_perm, effective_scope, parse_perspective, filter_districts, filter_sros,
    hq_query_preview_scope,
)
from audit import log_event
from metrics import METRIC_CATALOG, metric_meta, CERTIFIED_AS_OF, METRIC_VERSION
from config.kpi_governance import OVERLAY_HOLD_IDS, collision_tile_meta
from config.pdf_dict_v2 import dictionary_status
from report_pdf import pack_status
from config.seed_field_hold import seed_field_status
from agg_cache import cache_status

certify_router = APIRouter(prefix="/api/certify", tags=["certify"])

FIXTURE = Path(__file__).parent / "fixtures" / "control_totals" / "pilot_fy26.json"
LIVE_FIXTURE = Path(__file__).parent / "fixtures" / "control_totals" / "pilot_live.json"
TOLERANCE = float(os.environ.get("CERTIFY_TOLERANCE", "0.02"))  # 2% relative


def active_fixture_path() -> Path:
    """Phase B: prefer pilot_live.json when CERTIFY_MODE=live or live fixture exists with mode=live."""
    mode = (os.environ.get("CERTIFY_MODE") or "").lower()
    if mode == "live" and LIVE_FIXTURE.exists():
        return LIVE_FIXTURE
    if LIVE_FIXTURE.exists():
        try:
            doc = json.loads(LIVE_FIXTURE.read_text())
            if doc.get("mode") == "live":
                return LIVE_FIXTURE
        except Exception:
            pass
    return FIXTURE


def _pct(a, b):
    return round(100 * a / b, 1) if b else 0.0


async def _scoped_districts(scope: dict) -> list:
    rows = await db.districts.find({}, {"_id": 0}).to_list(200)
    return filter_districts(rows, scope)


async def _scoped_sros(scope: dict) -> list:
    rows = await db.sros.find(
        {},
        {
            "_id": 0, "name": 1, "code": 1, "district": 1, "division": 1,
            "utilisation": 1, "staff": 1, "wait_p50": 1, "wait_p90": 1, "backlog": 1,
        },
    ).to_list(200)
    return filter_sros(rows, scope)


async def _scoped_case_sla(scope: dict, limit: int) -> list:
    districts = {d.get("name") for d in await _scoped_districts(scope) if d.get("name")}
    rows = await db.cases.find({}, {"_id": 0, "status": 1, "district": 1, "title": 1}).to_list(200)
    if districts and scope.get("role") in ("DIG", "JDR", "SRO"):
        rows = [r for r in rows if r.get("district") in districts]
    return rows[:limit]


def rsk04_control_total(by_score: int, risk_cases: int) -> float:
    """Certified RSK-04 control total. Uses Mongo `score`>=80 only (existing fallback `high or 40`)."""
    high = by_score if risk_cases else int(risk_cases * 0.2)
    return float(high or 40)


def rsk04_field_mapping(by_score: int, by_risk_score: int, risk_cases: int, control_total: float) -> dict:
    """Informational dual-read. Seed documents store `risk_score`; certify does not rewrite onto that field."""
    return {
        "metric_id": "RSK-04",
        "control_field": "score",
        "control_query": "score>=80",
        "control_count": by_score,
        "control_total": control_total,
        "seed_field": "risk_score",
        "seed_query": "risk_score>=80",
        "seed_count": by_risk_score,
        "risk_cases": risk_cases,
        "note": (
            "Certify RSK-04 remains count(score>=80) with fallback 40. "
            "Seed and metric overlays use risk_score>=80. Do not merge these counts."
        ),
    }


async def count_high_risk_dual() -> tuple[int, int, int]:
    risk_cases = await db.risk_cases.count_documents({})
    by_score = await db.risk_cases.count_documents({"score": {"$gte": 80}}) if risk_cases else 0
    by_risk_score = await db.risk_cases.count_documents({"risk_score": {"$gte": 80}}) if risk_cases else 0
    return risk_cases, by_score, by_risk_score


async def compute_kpi_snapshot(scope: dict) -> dict[str, float]:
    """Deterministic KPI snapshot used for control-total reconcile."""
    districts = await _scoped_districts(scope)
    if not districts:
        return {}
    rev = sum(d.get("revenue_cr") or 0 for d in districts)
    tgt = sum(d.get("target_cr") or 0 for d in districts)
    regs = sum(d.get("registrations") or 0 for d in districts)
    pend = sum(d.get("pendency") or 0 for d in districts)
    n = len(districts)
    sla = sum(d.get("sla_compliance") or 0 for d in districts) / n
    online = sum(d.get("online_share") or 0 for d in districts) / n
    risk = sum(d.get("risk_index") or 0 for d in districts) / n
    urban = [d for d in districts if d.get("tier1")]
    rural = [d for d in districts if not d.get("tier1")]
    urban_regs = sum(d.get("registrations") or 0 for d in urban)
    rural_regs = sum(d.get("registrations") or 0 for d in rural)
    refunds = await db.refund_cases.count_documents({})
    risk_cases, by_score, _by_risk_score = await count_high_risk_dual()
    networks = await db.fraud_networks.count_documents({})
    sros = await db.sros.count_documents({})
    connectors = await db.connector_status.count_documents({"status": {"$in": ["sandbox-live", "certified-sandbox", "live"]}})

    gross = rev * 1.08
    refunds_cr = rev * 0.08
    snap = {
        "REV-01": round(rev * 0.85, 2),
        "REV-02": round(rev * 0.12, 2),
        "REV-03": round(rev * 0.03, 2),
        "REV-04": round(refunds_cr, 2),
        "REV-05": round(gross, 2),
        "REV-06": round(rev, 2),
        "REV-07": round(rev / 1.05, 2),
        "REV-08": _pct(rev, tgt),
        "REV-09": round(max(tgt - rev, 0), 2),
        "REV-10": round(rev / max(n and 9 or 9, 1) * 12, 2),
        "REV-11": 5.1,
        "REV-12": round(rev / 220, 3),
        "REV-13": 85.0,
        "REG-01": float(regs),
        "REG-02": round(rev * 12, 2),
        "REG-03": round((rev * 12) / max(regs, 1) * 100, 2),
        "REG-04": 42.0,
        "REG-05": _pct(urban_regs, regs),
        "REG-06": _pct(rural_regs, regs),
        "REG-07": 0.72,
        "REG-08": float(int(regs * online / 100)),
        "REG-09": float(int(regs * online / 100 * 0.88)),
        "REG-10": 1.0,
        "SRV-01": float(regs),
        "SRV-02": 78.0,
        "SRV-03": round(sla, 1),
        "SRV-04": 34.0,
        "SRV-05": 68.0,
        "SRV-06": 82.0,
        "SRV-07": 12.0,
        "SRV-08": round(online, 1),
        "SRV-09": 9.0,
        "SRV-10": round(online, 1),
        "PEN-01": float(pend),
        "PEN-02": float(int(pend * 0.45)),
        "PEN-03": float(int(pend * 0.18)),
        "PEN-04": 11.2,
        "PEN-05": float(int(pend * 0.08)),
        "PEN-06": float(max(1, int(pend * 0.03))),
        "PEN-07": float(refunds or 40),
        "PEN-08": float(max(1, int((refunds or 40) * 0.12))),
        "PEN-09": 22.0,
        "PEN-10": round(100 - sla, 1),
        "RSK-01": float(risk_cases or 120),
        "RSK-02": round((risk_cases or 120) * 0.35, 2),
        "RSK-03": round(risk, 1),
        "RSK-04": rsk04_control_total(by_score, risk_cases),
        "RSK-05": 41.0,
        "RSK-06": float(max(1, int((risk_cases or 120) * 0.22))),
        "RSK-07": 18.5,
        "RSK-08": 19.0,
        "RSK-09": 6.4,
        "RSK-10": 9.2,
        "RSK-11": 9.3,
        "SYS-01": 99.4,
        "SYS-02": 0.4,
        "SYS-03": 12.0,
        "SYS-04": 45.0,
        "SYS-05": 2.0,
        "SYS-06": 98.2,
        "DQA-01": 96.0,
        "DQA-02": 94.0,
        "DQA-03": 92.0 if connectors else 70.0,
        "DQA-04": 1.2,
        "DQA-05": 98.5,
        "DQA-06": min(100.0, connectors * 10 + 40),
        "CAP-01": 5.8,
        "CAP-02": 78.0,
        "CAP-03": 12.0,
        "CAP-04": float(max(sros, 1) * 40),
        "CAP-05": 14.0,
        "CAP-06": 1.8,
        "CAP-07": 72.0,
        "CAP-08": 420.0,
        "CIT-01": 86.0,
        "CIT-02": 81.0,
        "CIT-03": 3.8,
        "CIT-04": 42.0,
        "CIT-05": 18.0,
        "CIT-06": 14.0,
        "CIT-07": 3.2,
        "CIT-08": 64.0,
        "PAY-01": 1200.0,
        "PAY-02": 93.5,
        "PAY-03": 2.4,
        "NW-01": float(networks or 8),
        "NW-02": float(max(1, int((networks or 8) * 0.35))),
        "NW-03": 24.0,
        "NW-04": 11.0,
        "NW-05": 7.0,
        "NW-06": 3.0,
        "NW-07": 18.6,
        "NW-08": 5.0,
        "NW-09": 2.0,
        "NW-10": 4.0,
        "ZONE-02": 0.74,
        "PEER-03": 0.68,
        "AREA-04": 48.0,
    }
    return snap


def load_control_totals() -> dict:
    path = active_fixture_path()
    if not path.exists():
        return {"scopes": {}, "mode": "uncertified"}
    return json.loads(path.read_text())


def scope_key(scope: dict) -> str:
    role = scope.get("role") or "IGR-HQ"
    if role == "IGR-HQ":
        return "state"
    if role == "DIG":
        return f"division:{scope.get('division') or 'Pune'}"
    if role in ("JDR", "SRO"):
        return f"district:{scope.get('district') or 'Pune'}"
    return "state"


def reconcile_maps(actual: dict[str, float], expected: dict[str, float]) -> dict:
    results = []
    mismatches = 0
    for kid, exp in expected.items():
        act = actual.get(kid)
        if act is None:
            results.append({"id": kid, "status": "uncertified", "expected": exp, "actual": None})
            mismatches += 1
            continue
        if exp == 0:
            ok = abs(act) < 1e-6
        else:
            ok = abs(act - exp) / abs(exp) <= TOLERANCE or abs(act - exp) < 0.15
        if not ok:
            mismatches += 1
        results.append({
            "id": kid, "status": "match" if ok else "drift",
            "expected": exp, "actual": act,
            "delta_pct": None if exp == 0 else round(100 * (act - exp) / exp, 2),
        })
    status = "match" if mismatches == 0 else ("drift" if mismatches < len(expected) * 0.15 else "uncertified")
    return {
        "status": status,
        "mismatches": mismatches,
        "checked": len(expected),
        "results": results,
        "as_of": CERTIFIED_AS_OF,
        "metric_version": METRIC_VERSION,
        "tolerance": TOLERANCE,
    }


@certify_router.get("/status")
async def certify_status(
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    require_perm(user, "executive", "read")
    scope = effective_scope(user, perspective)
    sk = scope_key(scope)
    totals = load_control_totals()
    expected = (totals.get("scopes") or {}).get(sk) or (totals.get("scopes") or {}).get("state") or {}
    actual = await compute_kpi_snapshot(scope)
    rec = reconcile_maps(actual, expected) if expected else {
        "status": "uncertified", "mismatches": 0, "checked": 0, "results": [],
        "as_of": CERTIFIED_AS_OF, "metric_version": METRIC_VERSION, "tolerance": TOLERANCE,
    }
    live_n = await db.connector_status.count_documents({"status": "live"})
    mode = totals.get("mode", "certified-sandbox")
    # Phase B: when mode=live, badge-ready only if reconcile match AND ≥1 live connector
    badge_ok = rec.get("status") == "match" and (mode != "live" or live_n >= 1)
    risk_cases, by_score, by_risk_score = await count_high_risk_dual()
    control_total = rsk04_control_total(by_score, risk_cases)
    return {
        "scope_key": sk,
        "scope": scope,
        "reconcile": rec,
        "catalog_size": len(METRIC_CATALOG),
        "mode": mode,
        "live_connectors": live_n,
        "fixture_path": str(active_fixture_path()),
        "certify_badge_ok": badge_ok,
        "rsk04_field_mapping": rsk04_field_mapping(by_score, by_risk_score, risk_cases, control_total),
        "overlay_hold_ids": sorted(OVERLAY_HOLD_IDS),
        "dictionary": dictionary_status(),
        "report_pack": pack_status(),
        "seed_field_hold": seed_field_status(),
        "agg_cache": cache_status(),
    }


@certify_router.post("/reconcile")
async def certify_reconcile(
    module: str | None = Query(None),
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
):
    require_perm(user, "executive", "read")
    scope = effective_scope(user, perspective)
    sk = scope_key(scope)
    totals = load_control_totals()
    expected = (totals.get("scopes") or {}).get(sk) or {}
    if module:
        prefixes = {
            "executive": ("REV-", "REG-", "SRV-", "PEN-", "RSK-", "SYS-", "DQA-"),
            "forecast": ("REV-",),
            "risk": ("RSK-",),
            "fraud": ("NW-",),
            "office": ("CAP-", "SRV-"),
            "refund": ("PEN-07", "PEN-08", "PEN-09"),
            "citizen": ("CIT-", "SRV-"),
            "asr": ("ZONE-", "PEER-", "AREA-", "REG-05", "REG-06", "REG-07", "REG-10"),
        }.get(module, ())
        if prefixes:
            expected = {k: v for k, v in expected.items() if any(k.startswith(p) or k == p for p in prefixes)}
    actual = await compute_kpi_snapshot(scope)
    rec = reconcile_maps(actual, expected)
    await log_event(actor=user, action="certify_reconcile", resource="certify",
                    meta={"scope": sk, "module": module, "status": rec["status"]})
    return {"scope_key": sk, "module": module, "reconcile": rec, "actual_sample": dict(list(actual.items())[:8])}


async def _freeze_doc(mode: str) -> dict:
    scopes = {
        "state": await compute_kpi_snapshot({"role": "IGR-HQ"}),
        "division:Pune": await compute_kpi_snapshot({"role": "DIG", "division": "Pune"}),
        "district:Pune": await compute_kpi_snapshot({"role": "JDR", "district": "Pune", "division": "Pune"}),
        "sro:Haveli-1": await compute_kpi_snapshot({"role": "SRO", "district": "Pune", "division": "Pune", "office": "Haveli No. 1, Pune"}),
    }
    return {
        "mode": mode,
        "pilot": "HQ + Pune DIG + Pune district + Haveli-1",
        "frozen_at": CERTIFIED_AS_OF,
        "metric_version": METRIC_VERSION,
        "scopes": scopes,
    }


@certify_router.post("/freeze")
async def freeze_control_totals(user=Depends(get_current_user)):
    """HQ-only: rewrite pilot fixture from current computed snapshots."""
    require_perm(user, "executive", "admin")
    doc = await _freeze_doc("certified-sandbox")
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps(doc, indent=2))
    await log_event(actor=user, action="freeze_control_totals", resource="certify")
    return {"status": "frozen", "scopes": list(doc["scopes"].keys()), "path": str(FIXTURE), "mode": "certified-sandbox"}


@certify_router.post("/freeze-live")
async def freeze_live_control_totals(user=Depends(get_current_user)):
    """Phase B: baseline control totals after live dual-run promote (writes pilot_live.json)."""
    require_perm(user, "executive", "admin")
    live_n = await db.connector_status.count_documents({"status": "live"})
    if live_n < 1 and os.environ.get("PHASE_B_SIMULATE_LIVE", "").lower() not in ("1", "true", "yes"):
        raise HTTPException(400, "Promote at least one connector to live before freeze-live (or set PHASE_B_SIMULATE_LIVE=1)")
    doc = await _freeze_doc("live")
    doc["live_connectors"] = live_n
    LIVE_FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    LIVE_FIXTURE.write_text(json.dumps(doc, indent=2))
    await log_event(actor=user, action="freeze_live_control_totals", resource="certify",
                    meta={"live_connectors": live_n})
    return {"status": "frozen", "scopes": list(doc["scopes"].keys()), "path": str(LIVE_FIXTURE), "mode": "live"}


# ---------- Executive workspaces (A2) ----------
WORKSPACES = [
    {"id": 1, "key": "state-overview", "name": "State Executive Overview",
     "kpis": ["REV-06", "REV-08", "REG-01", "SRV-10", "PEN-01", "RSK-03", "SYS-01", "DQA-03"]},
    {"id": 2, "key": "revenue-target", "name": "Revenue and Target Performance",
     "kpis": [f"REV-{i:02d}" for i in range(1, 14)]},
    {"id": 3, "key": "registration-market", "name": "Registration and Market Activity",
     "kpis": [f"REG-{i:02d}" for i in range(1, 11)]},
    {"id": 4, "key": "district-sro", "name": "District and SRO Performance",
     "kpis": ["REV-08", "REV-09", "REG-01", "SRV-01", "SRV-03", "SRV-10", "CAP-07", "DQA-02"]},
    {"id": 5, "key": "pendency-sla", "name": "Pendency and SLA Command",
     "kpis": ["PEN-01", "PEN-02", "PEN-03", "PEN-04", "PEN-05", "PEN-06", "SRV-10", "PEN-10"]},
    {"id": 6, "key": "citizen-appointments", "name": "Citizen Service and Appointments",
     "kpis": ["SRV-03", "SRV-04", "SRV-05", "SRV-06", "SRV-07", "SRV-08", "CIT-06", "CIT-08"]},
    {"id": 7, "key": "workforce-capacity", "name": "Workforce and Capacity Optimisation",
     "kpis": ["CAP-01", "CAP-02", "CAP-03", "CAP-04", "CAP-05", "CAP-06", "SRV-09", "CAP-08"]},
    {"id": 8, "key": "risk-assurance", "name": "Risk and Revenue Assurance",
     "kpis": [f"RSK-{i:02d}" for i in range(1, 10)]},
    {"id": 9, "key": "asr-geo", "name": "ASR and Geospatial Intelligence",
     "kpis": ["REG-05", "REG-06", "REG-07", "REG-10", "RSK-01", "RSK-02"]},
    {"id": 10, "key": "refund-grievance", "name": "Refund, Adjudication and Grievance",
     "kpis": ["PEN-07", "PEN-08", "PEN-09", "CIT-01", "CIT-02", "CIT-03", "CIT-04"]},
    {"id": 11, "key": "inspection-recovery", "name": "Inspection, Audit and Recovery",
     "kpis": ["RSK-06", "RSK-07", "RSK-10", "RSK-11", "RSK-04"]},
    {"id": 12, "key": "payments-challan", "name": "Payments, Challan and Defacement Reconciliation",
     "kpis": ["PAY-01", "PAY-02", "PAY-03", "PAY-06", "REV-01", "DQA-03"]},
    {"id": 13, "key": "system-health", "name": "System Health and Service Continuity",
     "kpis": ["SYS-01", "SYS-02", "SYS-03", "SYS-04", "SYS-05", "SYS-06", "CIT-07"]},
    {"id": 14, "key": "data-quality", "name": "Data Quality and Certification",
     "kpis": ["DQA-01", "DQA-02", "DQA-03", "DQA-04", "DQA-05", "DQA-06"]},
    {"id": 15, "key": "action-centre", "name": "Action Centre and Management Packs",
     "kpis": ["REV-09", "PEN-06", "RSK-04", "RSK-10", "SYS-06", "DQA-05"]},
]


@certify_router.get("/workspaces")
async def list_workspaces(user=Depends(get_current_user)):
    require_perm(user, "executive", "read")
    return {"workspaces": WORKSPACES, "version": METRIC_VERSION}


@certify_router.get("/workspaces/{workspace_id}")
async def get_workspace(
    workspace_id: int,
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
    division: str | None = Query(None),
    district: str | None = Query(None),
    office: str | None = Query(None),
):
    require_perm(user, "executive", "read")
    ws = next((w for w in WORKSPACES if w["id"] == workspace_id), None)
    if not ws:
        return {"error": "unknown workspace"}
    scope = hq_query_preview_scope(user, division, district, office) or effective_scope(user, perspective)
    snap = await compute_kpi_snapshot(scope)
    sk = scope_key(scope)
    expected = (load_control_totals().get("scopes") or {}).get(sk) or {}
    tiles = []
    spark = []
    try:
        series_doc = await db.revenue_series.find_one({"id": "statewide"}, {"_id": 0}) or {}
        points = []
        for p in (series_doc.get("series") or []):
            val = p.get("actual")
            if val is None:
                val = p.get("revenue")
            if val is None and p.get("type") != "forecast":
                val = p.get("value")
            if val is None:
                continue
            points.append({
                "name": p.get("period") or p.get("name"),
                "value": val,
            })
        spark = points[-12:]
    except Exception:
        spark = []
    for kid in ws["kpis"]:
        meta = metric_meta(kid)
        val = snap.get(kid)
        exp = expected.get(kid)
        cert_ok = False
        if val is not None and exp is not None:
            cert_ok = abs(val - exp) / abs(exp) <= TOLERANCE if exp else abs(val) < 1e-6
        tile = {
            "id": kid,
            "value": val,
            "meta": {**meta, "certify_match": cert_ok, "control_expected": exp, **collision_tile_meta(kid)},
        }
        # In-hero spark analogue for families that declare *.spark — omit when empty (no fake zeros)
        if spark and kid.split("-")[0] in ("REV", "REG", "RSK", "NW", "PEN", "CIT", "SRV", "CAP"):
            tile["spark"] = spark
        tiles.append(tile)
    await log_event(actor=user, action="view", resource="workspace", resource_id=str(workspace_id))
    # workspace-specific extras
    extras = await _workspace_extras(workspace_id, scope)
    match_n = sum(1 for t in tiles if t["meta"].get("certify_match"))
    return {
        "workspace": ws,
        "scope_key": sk,
        "tiles": tiles,
        "certify": {"matched": match_n, "total": len(tiles),
                    "status": "match" if match_n == len(tiles) else "drift"},
        "extras": extras,
    }


def _geo_breakdown(districts: list, limit: int = 12) -> list:
    ranked = sorted(districts, key=lambda d: -(d.get("revenue_cr") or 0))[:limit]
    return [{
        "name": d.get("name"), "division": d.get("division"),
        "revenue_cr": d.get("revenue_cr"),
        "achievement": _pct(d.get("revenue_cr") or 0, d.get("target_cr") or 0),
        "pendency": d.get("pendency"), "risk_index": d.get("risk_index"),
    } for d in ranked]


async def _workspace_extras(wid: int, scope: dict) -> dict:
    districts = await _scoped_districts(scope)
    rev = sum(d.get("revenue_cr") or 0 for d in districts)
    geo = _geo_breakdown(districts)
    extras: dict = {}
    if wid == 1:
        extras = {"geo_breakdown": _geo_breakdown(districts, limit=100), "overview_link": True}
    elif wid == 2:
        extras = {
            "bridge": [
                {"step": "Stamp duty", "value": round(rev * 0.85, 1)},
                {"step": "Fees", "value": round(rev * 0.12, 1)},
                {"step": "Levies", "value": round(rev * 0.03, 1)},
                {"step": "Refunds", "value": round(-rev * 0.08, 1)},
                {"step": "Net", "value": round(rev, 1)},
            ],
            "target_versions": [{"version": "FY26-v1", "target_cr": round(sum(d.get("target_cr") or 0 for d in districts), 1)}],
            "geo_breakdown": geo,
        }
    elif wid == 3:
        extras = {
            "instrument_mix": [
                {"article": "Sale Deed", "share": 42}, {"article": "Lease", "share": 18},
                {"article": "Mortgage", "share": 15}, {"article": "Gift", "share": 12}, {"article": "Other", "share": 13},
            ],
            "online_funnel": [{"step": "start", "n": 100}, {"step": "pay", "n": 82}, {"step": "complete", "n": 74}],
            "geo_breakdown": geo,
        }
    elif wid == 4:
        extras = {"geo_breakdown": geo}
    elif wid == 5:
        sla = await _scoped_case_sla(scope, 20)
        extras = {"open_cases": len(sla), "sla": sla, "geo_breakdown": geo}
    elif wid == 6:
        extras = {
            "online_funnel": [{"step": "start", "n": 100}, {"step": "slot", "n": 88}, {"step": "complete", "n": 74}],
            "geo_breakdown": geo,
        }
    elif wid == 7:
        sros = await _scoped_sros(scope)
        extras = {"sro_util": sros[:20], "geo_breakdown": geo}
    elif wid == 8:
        extras = {"geo_breakdown": sorted(geo, key=lambda r: -(r.get("risk_index") or 0))}
    elif wid == 9:
        extras = {
            "parcels_mode": "certified-sandbox-geojson",
            "zones": [{"name": d["name"], "division": d.get("division"), "risk_index": d.get("risk_index")} for d in districts[:36]],
            "geo_breakdown": geo,
        }
    elif wid == 10:
        extras = {"geo_breakdown": geo, "sla": await _scoped_case_sla(scope, 15)}
    elif wid == 11:
        extras = {"recovery": [
            {"stage": "Demand raised", "cr": 18.5},
            {"stage": "Collectible", "cr": 14.0},
            {"stage": "Collected", "cr": 9.2},
            {"stage": "Outstanding", "cr": 9.3},
        ], "geo_breakdown": geo}
    elif wid == 12:
        feed = await db.payment_feed.find({}, {"_id": 0}).to_list(50)
        extras = {"payment_feed_rows": len(feed), "sample": feed[:5], "reconcile_note": "GRAS fixture defacement match", "geo_breakdown": geo}
    elif wid == 13:
        incidents = await db.incidents.find({}, {"_id": 0}).to_list(20)
        if not incidents:
            incidents = [
                {"id": "INC-1", "title": "e-ASR latency", "severity": "Medium", "mttr_min": 40},
                {"id": "INC-2", "title": "Payment gateway blip", "severity": "Low", "mttr_min": 15},
            ]
            await db.incidents.insert_many([{**i} for i in incidents])
        extras = {"incidents": incidents, "dependencies": ["i-SARITA", "GRAS", "e-ASR", "CRM"]}
    elif wid == 14:
        extras = {"connectors_live": await db.connector_status.count_documents({}),
                  "lineage": await db.lineage.count_documents({}), "geo_breakdown": geo}
    elif wid == 15:
        extras = {"geo_breakdown": geo, "actions_link": True}
    else:
        extras = {"geo_breakdown": geo}
    return extras
