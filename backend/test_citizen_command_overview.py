"""M1 executive command overview — mart-backed payload tests."""
from cj_journey_mart import compute_cei_trend
from cj_metric_calc import evaluate_kpi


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
    "funnel_12": [{"stage": "Information Discovery", "count": 1000}, {"stage": "Resolution / Feedback", "count": 820}],
    "form_starts": 900,
    "form_errors": 90,
    "support_started": 100,
    "support_repeat": 15,
    "support_resolved": 80,
    "support_classified": 80,
    "tech_errors": 25,
    "tech_requests": 5000,
    "griev_created": 40,
    "griev_resolved": 32,
    "grievance_themes": {"Payment failure": 20},
    "csat_scores": [4, 5, 3, 4],
    "effort_scores": [2.0, 2.5],
    "lang_counts": {"Marathi": 580, "Hindi": 220, "English": 200},
    "dq": {"event_coverage_pct": 100.0, "journey_linking_pct": 99.5, "missing_event_pct": 0.0, "duplicate_event_pct": 0.0, "classification_confidence": 90.0},
}


def test_command_kpis_from_mart():
    journey = {"funnel": [{"stage": "A", "count": 100}, {"stage": "B", "count": 50}]}
    k057 = evaluate_kpi("CJ-KPI-057", journey=journey, rollup=ROLLUP)
    k055 = evaluate_kpi("CJ-KPI-055", journey=journey, rollup=ROLLUP)
    assert k057.get("integration_status") == "event_mart"
    assert k057.get("value") is not None
    assert k055.get("integration_status") == "event_mart"
    assert k055.get("value") is not None


def test_cei_trend_from_csat_series():
    trend = compute_cei_trend(
        [{"month": "Apr", "csat": 4.0, "effort": 2.5}, {"month": "May", "csat": 4.2, "effort": 2.3}],
        ROLLUP,
    )
    assert len(trend) == 2
    assert trend[0]["cei"] is not None
    assert trend[0]["month"] == "Apr"
