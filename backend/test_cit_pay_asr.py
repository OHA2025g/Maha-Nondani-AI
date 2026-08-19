"""Citizen / Payment / ASR helpers — descriptive overlays only."""
from cit_pay_asr import (
    RECONCILE_NOTES,
    facts_pay_from_aggregate,
    overlay_from_citizen,
    overlay_from_zones,
    pay_count_from_facts,
    simulate_asr,
)
from metric_registry import get_governed_metric, modules_for
from semantic.drill import drill_for


JOURNEY = {
    "funnel": [{"stage": "Start", "count": 100}, {"stage": "End", "count": 80}],
    "csat_trend": [{"month": "Apr", "csat": 4.0}, {"month": "May", "csat": 4.2}],
}

ZONES = [
    {"zone_code": "ASR-PUN-001", "district": "Pune", "comparable_count": 10, "current_asr": 100, "market_rate": 120, "divergence_pct": 20, "transactions": 50},
    {"zone_code": "ASR-NAG-001", "district": "Nagpur", "comparable_count": 0, "current_asr": 80, "market_rate": 70, "divergence_pct": -12.5, "transactions": 20},
]


def test_cit_pay_asr_route():
    for mid in ("CIT-01", "PAY-01", "ZONE-02", "PEER-03", "AREA-04"):
        rec = get_governed_metric(mid)
        assert rec["id"] == mid
        mods = modules_for(mid)
        assert "hero" in mods


def test_cit_drill_and_asr_drill():
    cit = drill_for("CIT-01")
    assert cit[0] == "state" and "journey" in cit and "channel" in cit
    asr = drill_for("ZONE-02")
    assert asr[-1] == "comparable"


def test_overlay_abandonment_matches_citizen_js():
    snap = {"CIT-01": 86, "CIT-03": 3.8, "CIT-05": 18}
    out = overlay_from_citizen(snap, JOURNEY, [{"grievances": 5}, {"grievances": 7}])
    assert out["CIT-01"] == 12
    assert out["CIT-05"] == 20.0
    assert out["CIT-03"] == 4.1


def test_citizen_overlay_holds_cit06_despite_effort_index():
    snap = {"CIT-01": 86, "CIT-03": 3.8, "CIT-05": 18, "CIT-06": 14.0}
    journey = {**JOURNEY, "effort_index": 2.1, "booked": 100, "reschedule": 10, "fail": 4}
    out = overlay_from_citizen(snap, journey, [{"grievances": 5}])
    assert out["CIT-06"] == 14.0
    assert out["CIT-01"] == 5


def test_overlay_hold_restores_poisoned_dashboard_aliases():
    from config.kpi_governance import OVERLAY_HOLD_IDS, retain_overlay_hold_ids

    snap = {"CIT-06": 14.0, "PEER-03": 0.68, "NW-03": 24.0, "NW-05": 7.0, "NW-06": 3.0}
    poisoned = {**snap, "CIT-06": 2.1, "PEER-03": 11, "NW-03": 40, "NW-05": 99, "NW-06": 11.8}
    out = retain_overlay_hold_ids(poisoned, snap)
    assert OVERLAY_HOLD_IDS == frozenset({"CIT-06", "PEER-03", "NW-03", "NW-05", "NW-06"})
    for mid, val in snap.items():
        assert out[mid] == val


def test_pay_overlay_skips_mis_amount_on_pay01():
    values = {"PAY-01": 99.9, "PAY-02": 91.0, "PAY-04": 1.2, "PAY-05": 0.3}
    out = facts_pay_from_aggregate(values)
    assert "PAY-01" not in out
    assert out["PAY-02"] == 91.0
    assert out["PAY-06"] == 99.9
    assert pay_count_from_facts([{}, {}]) == 2


def test_zone_overlay_uses_comparable_count():
    snap = {"ZONE-02": 0.74, "PEER-03": 0.68, "AREA-04": 48}
    out = overlay_from_zones(snap, ZONES)
    assert out["ZONE-02"] == 0.5
    assert out["AREA-04"] == 2
    assert out["PEER-03"] == 0.68


def test_asr_simulate_matches_analytics_formula():
    res = simulate_asr(ZONES[0], 10)
    assert res["proposed_asr"] == 110
    assert res["kind"] == "simulation"
    assert res["revenue_impact_lakh"] == round(50 * 10 * 0.06 / 100000, 2)


def test_pay01_crosswalk_keeps_count_id():
    from pathlib import Path
    import json

    rec = get_governed_metric("PAY-01")
    assert rec["id"] == "PAY-01"
    assert rec["unit"] == "count"
    assert rec["formula"] == "Count(challans)"
    path = Path(__file__).resolve().parent / "config" / "kpi_crosswalk.json"
    collisions = {c["id"]: c for c in json.loads(path.read_text())["collisions"]}
    row = collisions["PAY-01"]
    assert row["status"] == "governed_conflict"
    assert "do_not_rename" in row["migration_decision"]
    assert "count" in row["canonical_decision"].lower()
    units = {s["unit"] for s in row["senses"]}
    assert "count" in units and any("Cr" in u or "₹" in u for u in units)


def test_semantic_gap_overlay_holds_in_crosswalk():
    from pathlib import Path
    import json

    path = Path(__file__).resolve().parent / "config" / "kpi_crosswalk.json"
    collisions = {c["id"]: c for c in json.loads(path.read_text())["collisions"]}
    for mid in ("CIT-06", "PEER-03", "NW-03", "NW-05", "NW-06"):
        row = collisions[mid]
        assert row["status"] == "semantic_gap"
        assert "do_not_rename" in row["migration_decision"]


def test_reconcile_notes_document_pay01_gap():
    blob = " ".join(RECONCILE_NOTES)
    assert "PAY-01" in blob
    assert "₹ Cr" in blob or "Cr" in blob
    assert "CIT-06" in blob
