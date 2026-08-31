"""MetricService tests — no live Mongo required."""
import os

os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27017")
os.environ.setdefault("DB_NAME", "maha_test")

from datetime import date

import pytest

from metric_errors import InvalidFilter, UnauthorizedMetric, UnauthorizedScope, UnknownMetric
from metric_query import enforce_scope, parse_metric_query
from metric_registry import is_known
from metric_service import MetricService, page_rows, page_exceptions, first_breach_offset, is_breach_row
from semantic.status_engine import ON_TRACK, WATCH


HQ = {"email": "admin@maha-nondani.gov.in", "role": "IGR-HQ"}
JDR = {"email": "jdr@maha-nondani.gov.in", "role": "JDR"}
NONE = {"email": "nobody@example.com", "role": "NONE"}

DISTRICTS = [
    {"name": "Pune", "division": "Pune", "revenue_cr": 100, "target_cr": 120, "registrations": 10, "pendency": 2, "risk_index": 20, "sla_compliance": 90, "online_share": 50, "tier1": True, "lat": 18.5, "lng": 73.8},
    {"name": "Satara", "division": "Pune", "revenue_cr": 40, "target_cr": 50, "registrations": 4, "pendency": 1, "risk_index": 15, "sla_compliance": 80, "online_share": 40, "tier1": False, "lat": 17.6, "lng": 74.0},
    {"name": "Nagpur", "division": "Nagpur", "revenue_cr": 80, "target_cr": 90, "registrations": 8, "pendency": 3, "risk_index": 30, "sla_compliance": 70, "online_share": 45, "tier1": True, "lat": 21.1, "lng": 79.0},
]


def test_valid_metric_definition():
    svc = MetricService()
    rec = svc.definition("REV-06")
    assert rec["canonical_id"] == "REV-06"
    assert rec["filters"]["supported"]
    assert rec["alias_of"] is None


def test_legacy_alias_resolves():
    svc = MetricService()
    rec = svc.definition("net_revenue_cr")
    assert rec["canonical_id"] == "REV-06"
    assert rec["alias_of"] == "REV-06"
    assert rec["deprecated_alias"] is True
    assert is_known(svc.resolve("Revenue Gap"))


def test_unknown_metric():
    svc = MetricService()
    with pytest.raises(UnknownMetric) as exc:
        svc.resolve("NOT-A-KPI")
    assert exc.value.code == "unknown_metric"
    assert exc.value.to_http().status_code == 404


def test_valid_filters():
    q = parse_metric_query("REV-06", {"fy": "2025-26", "district": "Pune", "article": "Sale Deed", "channel": "Online"})
    assert q.fy == "2025-26"
    assert q.district == "Pune"
    assert q.geo_level == "district"
    q2 = parse_metric_query("RSK-01", {"fy": "2025-26", "riskBand": "High", "dimension": "district"})
    assert q2.dimension == "district"
    q3 = parse_metric_query("REV-06", {"period": "2025-26", "from": "2025-04-01", "to": "2025-06-30"})
    assert q3.fy == "2025-26"
    assert q3.date_from == date(2025, 4, 1)


def test_invalid_filters():
    with pytest.raises(InvalidFilter) as exc:
        parse_metric_query("REV-06", {"fy": "2025-26", "week": "12"})
    assert exc.value.code == "invalid_filter"
    with pytest.raises(InvalidFilter):
        parse_metric_query("SYS-01", {"fy": "2025-26", "channel": "Online"})
    with pytest.raises(InvalidFilter):
        parse_metric_query("REV-06", {"from": "2024-01-01", "to": "2026-01-02"})
    with pytest.raises(InvalidFilter):
        parse_metric_query("REV-06", {"fy": "bad"})
    with pytest.raises(InvalidFilter):
        parse_metric_query("REV-06", {"dimension": "week"})


def test_permission_and_scope():
    svc = MetricService()
    rec = svc.authorize(HQ, "REV-06")
    assert rec["id"] == "REV-06"
    with pytest.raises(UnauthorizedMetric):
        svc.authorize(NONE, "REV-06")

    q = parse_metric_query("REV-06", {"fy": "2025-26", "district": "Nagpur"})
    with pytest.raises(UnauthorizedScope) as exc:
        enforce_scope({"role": "JDR", "division": "Pune", "district": "Pune"}, q)
    assert exc.value.code == "unauthorized_scope"

    ok = parse_metric_query("REV-06", {"fy": "2025-26", "geoLevel": "state"})
    clamped = enforce_scope({"role": "JDR", "division": "Pune", "district": "Pune"}, ok)
    assert clamped.geo_level == "district"
    assert clamped.district == "Pune"
    assert clamped.clamped is True

    hq_q = parse_metric_query("REV-06", {"fy": "2025-26", "district": "Nagpur"})
    hq_ok = enforce_scope({"role": "IGR-HQ", "division": None, "district": None}, hq_q)
    assert hq_ok.district == "Nagpur"


def test_summary_series_breakdown_compare_geo():
    svc = MetricService()
    rec = svc.definition("REV-06")
    q = parse_metric_query("REV-06", {"fy": "2025-26"})
    q.role = "IGR-HQ"
    snap = {"REV-06": 220.0, "REV-07": 200.0, "REV-11": 5.1}
    summary = svc.build_summary(rec, current=220.0, snap=snap, districts=DISTRICTS, query=q, rbac={"role": "IGR-HQ"})
    assert summary["summary"]["value"] == 220.0
    assert summary["summary"]["current_value"] == 220.0
    assert summary["summary"]["formatted"]
    assert summary["summary"]["status"] in (ON_TRACK, WATCH, "At Risk", "Critical")
    assert summary["metric"]["id"] == "REV-06"

    rsk = svc.definition("RSK-01")
    rsk_sum = svc.build_summary(rsk, current=12, snap={}, districts=DISTRICTS, query=parse_metric_query("RSK-01", {"fy": "2025-26"}), rbac={"role": "IGR-HQ"})
    assert rsk_sum["summary"]["value"] == 12

    cit = svc.definition("CIT-03")
    cit_sum = svc.build_summary(cit, current=3.8, snap={}, districts=DISTRICTS, query=parse_metric_query("CIT-03", {"fy": "2025-26"}), rbac={"role": "IGR-HQ"})
    assert cit_sum["summary"]["value"] == 3.8

    series = svc.build_series(rec, [{"period": "Apr-25", "revenue": 10, "target": 12}, {"period": "May-25", "revenue": 11, "target": 12}], "2025-26")
    assert len(series["series"]) == 2
    assert series["metric_id"] == "REV-06"
    assert series["series"][0]["cumulative"] == 10
    assert "prior" in series["series"][0]

    br = svc.build_breakdown(rec, level="state", key="Maharashtra", dimension="division", districts=DISTRICTS, sros=[], district=None)
    assert br["dimension"] == "division"
    assert br["rows"]
    names = {r["name"] for r in br["rows"]}
    assert "Pune" in names and "Nagpur" in names

    art = svc.build_breakdown(rec, level="sro", key="Haveli-1", dimension="article", districts=DISTRICTS, sros=[], district="Pune")
    assert art["dimension"] == "article"
    assert art["next_level"] == "article"
    assert art["rows"]
    art_tx = svc.build_breakdown(
        rec, level="sro", key="Haveli-1", dimension="article",
        districts=DISTRICTS, sros=[], district="Pune", article="Sale",
    )
    assert art_tx["next_level"] == "transaction"

    geo = svc.build_geo(rec, DISTRICTS)
    assert len(geo["points"]) == 3
    assert geo["points"][0]["name"]
    assert geo["unit"] == rec.get("unit")
    assert geo["scale"] in ("achievement", "risk", "magnitude")
    rsk_geo = svc.build_geo(svc.definition("RSK-01"), DISTRICTS)
    assert rsk_geo["scale"] == "risk"

    cmp_ = svc.build_compare(rec, 220.0, snap, "2025-26", "2024-25")
    assert cmp_["delta"] == 20.0
    assert cmp_["compare"]["fy"] == "2024-25"

    reg = svc.definition("REG-01")
    assert "funnel" in reg["page_modules"]
    assert "evidence" in rec["page_modules"]
    assert rec["drill_hierarchy"][-1] == "transaction"
    pen = svc.definition("PEN-01")
    assert "simulation" in pen["page_modules"]
    assert "exceptions" in pen["page_modules"]
    assert pen["drill_hierarchy"][-1] == "case"
    srv = svc.definition("SRV-03")
    assert "serviceType" in srv["filters"]["supported"]
    cap = svc.definition("CAP-02")
    assert "boxplot" in cap["page_modules"]


def test_exceptions_evidence_lineage_shapes():
    svc = MetricService()
    rec = svc.definition("DQA-01")
    assert rec.get("source_systems")
    assert rec.get("formula")
    rsk = svc.definition("RSK-04")
    assert "exceptions" in rsk["page_modules"]
    assert "waterfall" in rsk["page_modules"]
    assert rsk["drill_hierarchy"][-1] == "case"
    nw = svc.definition("NW-01")
    assert "evidence" in nw["page_modules"]
    assert "network" in nw["page_modules"]
    assert "network" in nw["drill_hierarchy"]
    related = rec.get("related_metrics")
    assert isinstance(related, list)


def test_phase1_collision_and_grain_notes():
    svc = MetricService()
    pay = svc.definition("PAY-01")
    assert pay.get("unit") == "count"
    assert pay.get("collision")
    assert pay["collision"].get("status")
    assert any("count" in n.lower() for n in pay.get("grain_notes") or [])
    sys = svc.definition("SYS-01")
    assert any("statewide" in n.lower() for n in sys.get("grain_notes") or [])
    rsk = svc.definition("RSK-04")
    assert any("Dual-read" in n for n in rsk.get("grain_notes") or [])
    peak = svc.definition("PEAK-01")
    assert any("Week" in n for n in peak.get("grain_notes") or [])
    zone = svc.definition("ZONE-02")
    assert any("ASR grain" in n for n in zone.get("grain_notes") or [])
    hold = svc.definition("PEER-03")
    assert hold.get("overlay_hold") is True


def test_page_rows_offset_limit():
    page, total = page_rows(list(range(40)), 25, 25)
    assert total == 40
    assert page == list(range(25, 40))
    empty, n = page_rows([], 0, 25)
    assert n == 0 and empty == []


def test_first_breach_offset_and_page_exceptions():
    rows = [
        {"id": "a", "severity": "Medium", "status": "Open"},
        {"id": "b", "severity": "Low", "status": "Open"},
        {"id": "c", "severity": "High", "status": "Breached", "remaining_sla": -1},
        {"id": "d", "score": 90},
    ]
    assert is_breach_row(rows[2])
    assert first_breach_offset(rows, 2) == 2
    sliced, total, breach = page_exceptions(rows, 0, 2)
    assert total == 4 and len(sliced) == 2 and breach == 2


def test_sparkline_module_for_spark_families():
    svc = MetricService(database=None)
    for mid in ("REV-06", "REG-01", "RSK-03", "PEN-01", "CIT-01", "SRV-03", "CAP-02", "NW-01"):
        mods = svc.definition(mid).get("page_modules") or []
        assert "sparkline" in mods, mid
