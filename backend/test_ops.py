"""Service / Pendency / Capacity helpers — descriptive only; office_simulate reused."""
from metric_registry import get_governed_metric, known_ids, modules_for
from ops import (
    RECONCILE_NOTES,
    ageing_from_snap,
    age_heatmap,
    case_in_age_bucket,
    facts_ops_from_aggregate,
    mask_case,
    scale_ops_snap,
    simulate_office,
    sro_overlay,
    wait_histogram,
)
from semantic.drill import drill_for
from semantic.filters import filters_for
from semantic.visuals import visuals_for


SNAP = {
    "PEN-01": 100.0, "PEN-02": 45.0, "PEN-03": 18.0, "PEN-05": 8.0, "PEN-06": 3.0,
    "PEN-07": 20.0, "PEN-08": 2.4, "PEN-09": 22.0, "PEN-10": 12.0,
    "SRV-01": 50.0, "SRV-02": 78.0, "SRV-03": 88.0, "SRV-04": 34.0, "SRV-05": 68.0,
    "SRV-06": 82.0, "SRV-07": 12.0, "SRV-08": 40.0, "SRV-09": 9.0, "SRV-10": 40.0,
    "CAP-02": 78.0, "CAP-04": 400.0, "CAP-05": 14.0, "CAP-07": 72.0,
}


def test_all_ops_route_and_modules():
    ids = [i for i in known_ids() if i.startswith(("SRV-", "PEN-", "CAP-"))]
    assert len(ids) >= 11 + 10 + 9
    for mid in ids:
        rec = get_governed_metric(mid)
        assert rec["id"] == mid
        mods = modules_for(mid)
        assert "hero" in mods and "exceptions" in mods and "simulation" in mods
        vis = {v["visual_type"] for v in visuals_for(mid)}
        assert "kpi" in vis and "heatmap" in vis and "funnel" in vis
        path = drill_for(mid)
        assert path[0] == "state"
        assert "sro" in path
        pack = filters_for(mid)
        assert "district" in pack["supported"]
        assert "sro" in pack["supported"]


def test_srv_pen_cap_drill_ends_at_case_or_slot():
    srv = drill_for("SRV-03")
    assert srv[-2] == "serviceType" and srv[-1] == "case"
    pen = drill_for("PEN-01")
    assert pen[-2] == "ageBucket" and pen[-1] == "case"
    cap = drill_for("CAP-02")
    assert "slot" in cap and cap[-1] == "case"
    assert drill_for("PEN-07")[-2] == "refundStage"


def test_scale_ops_uses_district_pendency_not_sro_backlog():
    scoped = [
        {"pendency": 40, "registrations": 10, "sla_compliance": 90, "online_share": 50, "name": "Pune"},
        {"pendency": 10, "registrations": 5, "sla_compliance": 80, "online_share": 40, "name": "Satara"},
    ]
    sros = [{"backlog": 999, "wait_p50": 20, "wait_p90": 40, "first_time_right": 70, "no_show_rate": 8, "demand": 100, "capacity": 80, "score": 60, "staff": 5}]
    out = scale_ops_snap(dict(SNAP), pend_share=0.5, scoped_districts=scoped, scoped_sros=sros)
    assert out["PEN-01"] == 50.0
    assert out["PEN-02"] == 22.0
    assert out["PEN-03"] == 9.0
    assert out["SRV-01"] == 15.0
    assert out["SRV-03"] == 85.0
    assert out["PEN-10"] == 15.0
    assert out["SRV-04"] == 20.0
    assert out["CAP-02"] == 125.0


def test_age_buckets_from_catalog_ratios():
    rows = ageing_from_snap({"PEN-01": 100, "PEN-02": 45, "PEN-03": 18, "PEN-08": 4})
    by = {r["bucket"]: r["count"] for r in rows}
    assert by["0–7"] == 55
    assert by["8–30"] == 27
    assert by["31–90"] == 18
    assert by["90+"] == 4
    assert all(r["attribution"] == "descriptive" for r in rows)


def test_simulate_matches_office_formula():
    sro = {"code": "H1", "name": "Haveli", "staff": 10, "wait_p50": 40, "wait_p90": 80, "utilisation": 100}
    out = simulate_office(sro, added_staff=10, added_counters=2)
    # staff 10→20 factor 0.5; counters 2 → * (1-0.10) = 0.9 → wait 40*0.5*0.9 = 18
    assert out["kind"] == "simulation"
    assert out["after"]["staff"] == 20
    assert out["after"]["wait_p50"] == 18
    assert out["after"]["wait_p90"] == 36
    assert out["after"]["utilisation"] == 50.0
    hours = simulate_office(sro, added_staff=0, added_counters=0, extended_hours=2)
    counters = simulate_office(sro, added_staff=0, added_counters=2, extended_hours=0)
    assert hours["after"]["wait_p50"] == counters["after"]["wait_p50"]


def test_facts_overlay_skips_pen01_and_wait():
    values = {"PEN-01": 9, "SRV-04": 12, "SRV-06": 70, "SRV-11": 4.2, "CAP-09": 3, "CAP-02": 99, "REG-15": 8}
    out = facts_ops_from_aggregate(values)
    assert "PEN-01" not in out
    assert "SRV-04" not in out
    assert "CAP-02" not in out
    assert out["SRV-06"] == 70
    assert out["CAP-09"] == 3


def test_mask_case_non_hq():
    row = {"id": "C-1", "officer": "Asha", "district": "Pune", "stage": "Scrutiny", "age_days": 12}
    hq = mask_case(row, "IGR-HQ")
    assert hq["officer"] == "Asha"
    jdr = mask_case(row, "JDR")
    assert jdr["officer"] == "masked"


def test_sro_overlay_empty():
    assert sro_overlay([]) == {}


def test_reconcile_notes_document_office_vs_certify():
    blob = " ".join(RECONCILE_NOTES)
    assert "SRV-04" in blob
    assert "CAP-02" in blob
    assert "PEN-01" in blob
    assert "simulation" in blob.lower() or "office_simulate" in blob


def test_wait_histogram_omits_empty_buckets():
    rows = wait_histogram([{"wait_p50": 10}, {"wait_p50": 12}])
    assert rows
    assert all(r["count"] > 0 for r in rows)
    assert "90+" not in {r["bucket"] for r in rows}


def test_age_heatmap_columns_are_age_bucket():
    rows = age_heatmap([{"name": "Pune", "pendency": 100}], {"PEN-02": 45, "PEN-03": 18})
    assert {r["ageBucket"] for r in rows} <= {"0–7", "8–30", "31–90"}
    assert all("ageBucket" in r for r in rows)


def test_case_in_age_bucket_aligns_31_plus():
    assert case_in_age_bucket({"age_days": 40}, "31–90")
    assert case_in_age_bucket({"age_bucket": "31+"}, "31–90")
    assert not case_in_age_bucket({"age_days": 3}, "8–30")
