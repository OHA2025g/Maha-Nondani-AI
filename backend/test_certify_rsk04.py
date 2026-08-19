"""RSK-04 certify control total vs seed risk_score dual-read — no live Mongo required."""
import os

os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27017")
os.environ.setdefault("DB_NAME", "maha_test")

from certify import rsk04_control_total, rsk04_field_mapping


def test_rsk04_control_stays_on_score_when_seed_differs():
    total = rsk04_control_total(by_score=0, risk_cases=200)
    assert total == 40.0
    meta = rsk04_field_mapping(0, 87, 200, total)
    assert meta["control_field"] == "score"
    assert meta["seed_field"] == "risk_score"
    assert meta["control_count"] == 0
    assert meta["seed_count"] == 87
    assert meta["control_total"] == 40.0
    assert meta["control_total"] != meta["seed_count"]


def test_rsk04_uses_score_count_when_present():
    total = rsk04_control_total(by_score=12, risk_cases=200)
    assert total == 12.0
    meta = rsk04_field_mapping(12, 87, 200, total)
    assert meta["control_total"] == 12.0
    assert meta["seed_count"] == 87


def test_overlay_hold_ids_are_semantic_gaps():
    from config.kpi_governance import OVERLAY_HOLD_IDS

    assert OVERLAY_HOLD_IDS == frozenset({"CIT-06", "PEER-03", "NW-03", "NW-05", "NW-06"})
