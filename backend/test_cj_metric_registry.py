"""Citizen Journey KPI registry and calculation tests."""
from cj_metric_calc import (
    delta,
    evaluate_from_journey,
    funnel_completion,
    safe_pct,
    stage_conversions,
    status_for,
)
from cj_metric_registry import (
    CJ_METRIC_CATALOG,
    cj_known_ids,
    get_cj_metric,
    is_cj_known,
    list_cj_metrics,
)

JOURNEY = {
    "funnel": [
        {"stage": "Start", "count": 100},
        {"stage": "Mid", "count": 80},
        {"stage": "End", "count": 80},
    ],
    "csat_trend": [{"month": "Apr", "csat": 4.0, "effort": 2.5}, {"month": "May", "csat": 5.0, "effort": 2.0}],
    "frictions": [{"stage": "Search", "issue": "Errors", "value": 40}, {"stage": "Payment", "issue": "Retries", "value": 60}],
    "call_drivers": [{"driver": "Payment Failure", "calls": 100, "avoidable": 50}],
}


def test_registry_has_62_kpis():
    assert len(cj_known_ids()) == 62
    assert len(CJ_METRIC_CATALOG) == 62
    for i in range(1, 63):
        assert is_cj_known(f"CJ-KPI-{i:03d}")


def test_each_kpi_has_required_metadata():
    required = {"id", "name", "formula", "unit", "direction", "module_id", "family", "owner", "version"}
    for kid in cj_known_ids():
        rec = get_cj_metric(kid)
        assert required.issubset(rec.keys())
        assert rec["id"] == kid
        assert rec["module_id"].startswith("M")


def test_list_filters():
    journey = list_cj_metrics(family="Journey")
    assert len(journey) == 8
    mod = list_cj_metrics(module="M4")
    assert all(r["module_id"] == "M4" for r in mod)


def test_safe_pct_zero_denominator():
    assert safe_pct(10, 0) is None
    assert safe_pct(80, 100) == 80.0


def test_funnel_completion_normal_case():
    stats = funnel_completion(JOURNEY["funnel"])
    assert stats["starts"] == 100
    assert stats["completions"] == 80
    assert stats["completion_rate"] == 80.0
    assert stats["abandonment_rate"] == 20.0


def test_stage_conversions():
    rows = stage_conversions(JOURNEY["funnel"])
    assert rows[0]["conversion_rate"] == 80.0
    assert rows[0]["drop_off_rate"] == 20.0


def test_evaluate_journey_kpis():
    e2 = evaluate_from_journey("CJ-KPI-002", JOURNEY)
    assert e2["value"] == 80.0
    assert e2["integration_status"] == "seed_mart"
    e3 = evaluate_from_journey("CJ-KPI-003", JOURNEY)
    assert e3["value"] == 20.0
    pending = evaluate_from_journey("CJ-KPI-021", JOURNEY)
    assert pending["integration_status"] == "pending_mart"
    assert pending["value"] is None


def test_delta_and_status():
    d = delta(80, 75)
    assert d["absolute"] == 5
    assert status_for(85, direction="higher_is_better", target=80, warning=75, critical=70) == "on_track"
    assert status_for(23, direction="lower_is_better", target=20, warning=22, critical=25) == "warning"
