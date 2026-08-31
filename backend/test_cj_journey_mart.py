"""Citizen Journey event mart — stitching, rollups, and KPI evaluation."""
from datetime import datetime, timezone

from cj_journey_mart import (
    EVENT_CATALOGUE,
    JOURNEY_STAGES,
    _build_journey_events,
    stage_from_slug,
    stage_slug,
    stitch_journey_path,
    validate_event,
)
from cj_metric_calc import evaluate_from_mart, evaluate_kpi


def test_journey_stages_count():
    assert len(JOURNEY_STAGES) == 12


def test_event_catalogue_maps_to_stages():
    for ev in EVENT_CATALOGUE:
        assert ev["stage"] in JOURNEY_STAGES
        assert ev["name"]


def test_validate_event_rejects_unknown():
    errs = validate_event({"event_id": "1", "event_name": "not_real", "journey_id": "J1", "timestamp": "t"})
    assert "unknown_event_name" in errs


def test_validate_event_accepts_catalogue_event():
    assert validate_event({
        "event_id": "1",
        "event_name": "journey_started",
        "journey_id": "J1",
        "timestamp": "2025-04-01T00:00:00Z",
    }) == []


def test_stitch_journey_path_orders_by_timestamp():
    events = [
        {"event_id": "b", "event_name": "form_started", "timestamp": "2025-04-01T02:00:00Z", "journey_id": "J1"},
        {"event_id": "a", "event_name": "journey_started", "timestamp": "2025-04-01T01:00:00Z", "journey_id": "J1"},
    ]
    path = stitch_journey_path(events)
    assert path[0]["event_name"] == "journey_started"
    assert path[1]["event_name"] == "form_started"
    assert path[0]["journey_stage"] == "Information Discovery"
    assert path[1]["journey_stage"] == "Application / Forms"


def test_build_journey_events_produces_stitched_path():
    base = datetime(2025, 4, 1, tzinfo=timezone.utc)
    journey, events = _build_journey_events(
        7,
        district="Pune",
        division="Pune",
        sro="SRO-001",
        service="Sale Deed",
        language="Marathi",
        device="mobile",
        browser="Chrome",
        channel="online",
        base_ts=base,
    )
    assert journey["journey_id"].startswith("JNY-")
    assert events[0]["event_name"] == "journey_started"
    path = stitch_journey_path(events)
    stages = {p["journey_stage"] for p in path}
    assert "Information Discovery" in stages
    assert journey["outcome"] in ("completed", "abandoned")


ROLLUP = {
    "journey_count": 1000,
    "starts": 1000,
    "completed": 820,
    "abandoned": 180,
    "first_time_completed": 700,
    "digital_completed": 500,
    "digital_starts": 700,
    "multi_attempt": 120,
    "durations_hours": [24.0, 48.0, 72.0],
    "funnel_12": [{"stage": s, "count": 1000 - i * 50} for i, s in enumerate(JOURNEY_STAGES)],
    "search_total": 800,
    "search_success": 680,
    "form_starts": 900,
    "form_done": 850,
    "form_errors": 90,
    "form_saved": 200,
    "auth_attempts": 600,
    "auth_ok": 570,
    "otp_fail": 30,
    "pay_started": 800,
    "pay_ok": 760,
    "pay_fail": 40,
    "pay_fail_abandon": 15,
    "appt_search": 750,
    "appt_booked": 720,
    "appt_resched": 50,
    "appt_cancel": 20,
    "appt_noshow": 30,
    "griev_created": 40,
    "griev_resolved": 32,
    "support_started": 100,
    "support_resolved": 80,
    "tech_errors": 25,
    "tech_requests": 5000,
    "csat_scores": [4, 5, 3, 5, 4],
    "effort_scores": [2.0, 2.5, 3.0],
    "lang_counts": {"Marathi": 580, "Hindi": 220, "English": 200},
    "dq": {
        "event_coverage_pct": 100.0,
        "journey_linking_pct": 99.5,
        "missing_event_pct": 0.0,
        "duplicate_event_pct": 0.0,
    },
}


def test_evaluate_from_mart_core_kpis():
    assert evaluate_from_mart("CJ-KPI-001", ROLLUP)["value"] == 1000
    assert evaluate_from_mart("CJ-KPI-002", ROLLUP)["value"] == 82.0
    assert evaluate_from_mart("CJ-KPI-003", ROLLUP)["value"] == 18.0
    assert evaluate_from_mart("CJ-KPI-006", ROLLUP)["integration_status"] == "event_mart"
    assert evaluate_from_mart("CJ-KPI-058", ROLLUP)["value"] == 100.0


def test_evaluate_kpi_prefers_mart():
    journey = {"funnel": [{"stage": "A", "count": 100}, {"stage": "B", "count": 50}]}
    ev = evaluate_kpi("CJ-KPI-002", journey=journey, rollup=ROLLUP)
    assert ev["value"] == 82.0
    assert ev["integration_status"] == "event_mart"


def test_stage_slug_roundtrip():
    assert stage_slug("Application / Forms") == "application-forms"
    assert stage_from_slug("application-forms") == "Application / Forms"
    assert stage_from_slug("unknown") is None


def test_m4_m5_m6_kpis_from_rollup():
    rollup = {
        "journey_count": 1000,
        "starts": 1000,
        "completed": 800,
        "form_corrected": 40,
        "form_done": 850,
        "form_resubmitted": 60,
        "reconciliation_hours": [2.0, 4.0, 8.0, 12.0],
        "appt_lead_days": [3.0, 5.0, 7.0],
        "office_wait_minutes": [15.0, 30.0, 45.0],
        "office_service_minutes": [20.0, 35.0],
        "office_journeys": 400,
        "office_ftr": 320,
        "repeat_visits": 50,
        "pay_started": 800,
        "pay_ok": 760,
    }
    assert evaluate_from_mart("CJ-KPI-013", rollup)["integration_status"] == "event_mart"
    assert evaluate_from_mart("CJ-KPI-026", rollup)["value"] == 6.0
    assert evaluate_from_mart("CJ-KPI-029", rollup)["value"] == 5.0
    assert evaluate_from_mart("CJ-KPI-034", rollup)["value"] == 30.0
    assert evaluate_from_mart("CJ-KPI-036", rollup)["value"] == 80.0


def test_m7_m10_kpis_from_rollup():
    rollup = {
        "journey_count": 1000,
        "starts": 1000,
        "completed": 800,
        "support_started": 120,
        "support_resolved": 90,
        "support_repeat": 18,
        "support_handle_minutes": [5.0, 10.0, 15.0, 20.0],
        "support_avoidable": 30,
        "support_classified": 90,
        "griev_created": 40,
        "griev_resolved": 32,
        "grievance_resolution_hours": [24.0, 48.0, 72.0],
        "grievance_severity": [40.0, 60.0, 80.0],
        "csat_scores": [4, 5, 3, 4],
        "effort_scores": [2.0, 2.5],
        "lang_counts": {"Marathi": 500, "Hindi": 300, "English": 200},
        "language_switches": 45,
        "multilingual_sessions": 500,
    }
    assert evaluate_from_mart("CJ-KPI-039", rollup)["value"] == 12.5
    assert evaluate_from_mart("CJ-KPI-043", rollup)["integration_status"] == "event_mart"
    assert evaluate_from_mart("CJ-KPI-045", rollup)["value"] == 60.0
    assert evaluate_from_mart("CJ-KPI-046", rollup)["integration_status"] == "event_mart"
    assert evaluate_from_mart("CJ-KPI-050", rollup)["value"] == 9.0


def test_m11_m13_kpis_from_rollup():
    rollup = {
        "journey_count": 1000,
        "starts": 1000,
        "completed": 800,
        "abandoned": 200,
        "tech_errors": 50,
        "tech_requests": 5000,
        "journeys_with_tech_error": 40,
        "tech_error_abandon": 12,
        "latency_ms": [900.0, 1200.0, 1800.0, 2400.0],
        "support_started": 100,
        "support_repeat": 15,
        "form_starts": 900,
        "form_errors": 90,
        "grievance_themes": {"Payment failure": 20, "Queue wait": 10},
        "pay_fail": 30,
        "support_avoidable": 25,
    }
    assert evaluate_from_mart("CJ-KPI-051", rollup)["value"] == 1.0
    assert evaluate_from_mart("CJ-KPI-052", rollup)["value"] == 30.0
    assert evaluate_from_mart("CJ-KPI-053", rollup)["value"] == 96.0
    assert evaluate_from_mart("CJ-KPI-054", rollup)["value"] == 1500.0
    assert evaluate_from_mart("CJ-KPI-055", rollup)["integration_status"] == "event_mart"
    assert evaluate_from_mart("CJ-KPI-056", rollup)["integration_status"] == "event_mart"


def test_m14_m15_kpis_from_rollup():
    rollup = {
        "journey_count": 1000,
        "starts": 1000,
        "dq": {
            "event_coverage_pct": 100.0,
            "journey_linking_pct": 99.5,
            "missing_event_pct": 0.0,
            "duplicate_event_pct": 0.12,
            "classification_confidence": 92.5,
        },
    }
    assert evaluate_from_mart("CJ-KPI-058", rollup)["value"] == 100.0
    assert evaluate_from_mart("CJ-KPI-059", rollup)["value"] == 99.5
    assert evaluate_from_mart("CJ-KPI-060", rollup)["value"] == 0.0
    assert evaluate_from_mart("CJ-KPI-061", rollup)["value"] == 0.12
    assert evaluate_from_mart("CJ-KPI-062", rollup)["value"] == 92.5

