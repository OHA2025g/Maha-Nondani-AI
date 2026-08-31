"""Phase 9 — formula coverage for all 62 CJ-KPIs from event-mart rollups."""
from __future__ import annotations

import pytest

from cj_journey_mart import JOURNEY_STAGES
from cj_metric_calc import evaluate_from_mart, evaluate_kpi
from cj_metric_registry import cj_known_ids

FULL_ROLLUP = {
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
    "form_corrected": 40,
    "form_resubmitted": 60,
    "auth_attempts": 600,
    "auth_ok": 570,
    "otp_fail": 30,
    "pay_started": 800,
    "pay_ok": 760,
    "pay_fail": 40,
    "pay_fail_abandon": 15,
    "reconciliation_hours": [2.0, 4.0, 8.0, 12.0],
    "appt_search": 750,
    "appt_booked": 720,
    "appt_resched": 50,
    "appt_cancel": 20,
    "appt_noshow": 30,
    "appt_lead_days": [3.0, 5.0, 7.0],
    "office_wait_minutes": [15.0, 30.0, 45.0],
    "office_service_minutes": [20.0, 35.0],
    "office_journeys": 400,
    "office_ftr": 320,
    "repeat_visits": 50,
    "griev_created": 40,
    "griev_resolved": 32,
    "grievance_resolution_hours": [24.0, 48.0, 72.0],
    "grievance_severity": [40.0, 60.0, 80.0],
    "grievance_themes": {"Payment failure": 20, "Queue wait": 10},
    "support_started": 120,
    "support_resolved": 90,
    "support_repeat": 18,
    "support_handle_minutes": [5.0, 10.0, 15.0, 20.0],
    "support_avoidable": 30,
    "support_classified": 90,
    "tech_errors": 50,
    "tech_requests": 5000,
    "journeys_with_tech_error": 40,
    "tech_error_abandon": 12,
    "latency_ms": [900.0, 1200.0, 1800.0, 2400.0],
    "csat_scores": [4, 5, 3, 4],
    "effort_scores": [2.0, 2.5],
    "lang_counts": {"Marathi": 500, "Hindi": 300, "English": 200},
    "language_switches": 45,
    "multilingual_sessions": 500,
    "dq": {
        "event_coverage_pct": 100.0,
        "journey_linking_pct": 99.5,
        "missing_event_pct": 0.0,
        "duplicate_event_pct": 0.12,
        "classification_confidence": 92.5,
    },
}


@pytest.mark.parametrize("kpi_id", cj_known_ids())
def test_all_cj_kpis_compute_from_mart(kpi_id: str):
    ev = evaluate_from_mart(kpi_id, FULL_ROLLUP)
    assert ev.get("integration_status") == "event_mart", f"{kpi_id}: {ev}"
    assert ev.get("value") is not None, f"{kpi_id}: missing value"


def test_evaluate_kpi_prefers_mart_over_fixture():
    journey = {"funnel": [{"stage": "A", "count": 100}, {"stage": "B", "count": 50}]}
    ev = evaluate_kpi("CJ-KPI-002", journey=journey, rollup=FULL_ROLLUP)
    assert ev["value"] == 82.0
    assert ev["integration_status"] == "event_mart"


def test_registry_has_62_kpis():
    assert len(cj_known_ids()) == 62
