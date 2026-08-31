"""Citizen Journey KPI registry — 62 governed CJ-KPI definitions.

Separate namespace from pdf-dict-v1 `CIT-*` catalog. Cross-links use `catalog_analog`.
Does not modify `backend/metrics.py`.
"""
from __future__ import annotations

CJ_METRIC_VERSION = "cj-kpi-v1"

CJ_MODULES = {
    "M1": "Citizen Experience Executive Command Centre",
    "M2": "Journey Funnel & Path Analytics",
    "M3": "Friction Analytics",
    "M4": "Digital Experience Analytics",
    "M5": "Payment Experience",
    "M6": "Appointment & Office Experience",
    "M7": "Call Centre & Support Analytics",
    "M8": "Grievance Intelligence",
    "M9": "Citizen Satisfaction & Feedback",
    "M10": "Language & Accessibility Analytics",
    "M11": "Journey Mining & Cohort Analytics",
    "M12": "Incident Correlation & Root Cause",
    "M13": "Improvement Backlog & Experimentation",
    "M14": "Data Quality & Observability",
    "M15": "KPI Governance / Metric Dictionary",
}

CJ_DEFAULT_FILTERS = [
    "fy", "dateFrom", "dateTo", "division", "district", "sro", "service",
    "documentCategory", "journeyStage", "language", "channel", "device",
    "browser", "os", "paymentMethod", "journeyOutcome", "citizenCohort",
    "appointmentType", "issueCategory", "releaseVersion", "experimentVariant",
]

CJ_DRILL_HIERARCHY = [
    "state", "division", "district", "sro", "service", "journey",
    "journeyStage", "rootCause",
]

STATUS_RULES = {
    "higher_is_better": {"warning": 0.9, "critical": 0.8},
    "lower_is_better": {"warning": 1.1, "critical": 1.25},
    "context": None,
}


def _kpi(
    num: int,
    name: str,
    *,
    module: str,
    family: str,
    formula: str,
    numerator: str | None = None,
    denominator: str | None = None,
    unit: str = "%",
    direction: str = "higher_is_better",
    aggregation: str = "ratio",
    grain: str = "statewide",
    dimensions: list[str] | None = None,
    target: float | None = None,
    warning: float | None = None,
    critical: float | None = None,
    primary_visual: str = "trend",
    drill: list[str] | None = None,
    related: list[str] | None = None,
    sources: list[str] | None = None,
    dq_dep: str | None = None,
    catalog_analog: str | None = None,
    owner: str = "Citizen Service",
    refresh: str = "Daily",
    percentile: bool = False,
) -> dict:
    kid = f"CJ-KPI-{num:03d}"
    return {
        "id": kid,
        "name": name,
        "label": name,
        "description": formula,
        "business_meaning": f"Governed citizen journey metric: {name}.",
        "formula": formula,
        "numerator": numerator,
        "denominator": denominator,
        "unit": unit,
        "direction": direction,
        "aggregation": aggregation,
        "grain": grain,
        "dimensions": dimensions or list(CJ_DEFAULT_FILTERS),
        "default_dimensions": ["fy", "district"],
        "module_id": module,
        "module_name": CJ_MODULES[module],
        "family": family,
        "target": target,
        "warning_threshold": warning,
        "critical_threshold": critical,
        "primary_visual": primary_visual,
        "secondary_visuals": ["breakdown", "distribution"] if percentile else ["breakdown", "trend"],
        "drill_hierarchy": drill or list(CJ_DRILL_HIERARCHY),
        "related_metrics": related or [],
        "catalog_analog": catalog_analog,
        "source_systems": sources or ["citizen_journey_mart"],
        "source_datasets": sources or ["citizen_journey"],
        "refresh_frequency": refresh,
        "data_quality_dependency": dq_dep,
        "owner": owner,
        "technical_owner": "MAHA-NONDANI platform",
        "data_steward": owner,
        "version": CJ_METRIC_VERSION,
        "effective_from": CJ_METRIC_VERSION,
        "permissions": {"module": "citizen", "action": "read"},
        "data_classification": "official-sensitive",
        "pii_classification": "none",
        "active": True,
        "percentile_report": percentile,
        "page_modules": [
            "identity", "hero", "status", "target", "trend", "breakdown",
            "distribution", "related", "freshness", "lineage", "export",
        ],
    }


# Family 1 — Journey (8)
_JOURNEY = [
    _kpi(1, "Journey Starts", module="M2", family="Journey",
         formula="COUNT(valid journey_id starts)", unit="count", direction="context",
         aggregation="sum", catalog_analog="REG-08", related=["CJ-KPI-002", "CJ-KPI-003"]),
    _kpi(2, "Journey Completion Rate", module="M1", family="Journey",
         formula="completed journeys / valid journey starts × 100",
         numerator="completed journeys", denominator="valid journey starts",
         target=75.0, warning=70.0, critical=65.0, catalog_analog="SRV-01",
         related=["CJ-KPI-003", "CJ-KPI-006", "CJ-KPI-057"]),
    _kpi(3, "Abandonment Rate", module="M1", family="Journey",
         formula="abandoned journeys / valid journey starts × 100",
         direction="lower_is_better", target=20.0, warning=22.0, critical=25.0,
         catalog_analog="CIT-05", related=["CJ-KPI-002", "CJ-KPI-055"]),
    _kpi(4, "Stage Conversion Rate", module="M2", family="Journey",
         formula="next-stage users / current-stage users × 100",
         primary_visual="funnel", related=["CJ-KPI-005"]),
    _kpi(5, "Stage Drop-Off Rate", module="M2", family="Journey",
         formula="1 - stage conversion rate", direction="lower_is_better",
         primary_visual="funnel", related=["CJ-KPI-004"]),
    _kpi(6, "First-Time Completion Rate", module="M1", family="Journey",
         formula="first-attempt completions / completed journeys × 100",
         catalog_analog="SRV-02", target=80.0),
    _kpi(7, "End-to-End Journey Time", module="M1", family="Journey",
         formula="success_timestamp - journey_start_timestamp",
         unit="days", direction="lower_is_better", aggregation="median",
         percentile=True, catalog_analog="SRV-11", target=7.0),
    _kpi(8, "Digital Task Completion Rate", module="M4", family="Journey",
         formula="digital task successes / valid task starts × 100",
         catalog_analog="SRV-10", target=70.0),
]

# Family 2 — Citizen Effort (6)
_EFFORT = [
    _kpi(9, "Citizen Effort Index", module="M1", family="Effort",
         formula="Configurable weighted normalised score 0–100 (screens, time, errors, retries, calls, visits, corrections)",
         unit="score", direction="lower_is_better", target=30.0,
         catalog_analog="CIT-06", related=["CJ-KPI-047", "CJ-KPI-055"]),
    _kpi(10, "Repeat Visit Rate", module="M6", family="Effort",
         formula="journeys with >1 office visit / journeys involving office visit × 100",
         direction="lower_is_better", target=15.0),
    _kpi(11, "Repeat Contact Rate", module="M7", family="Effort",
         formula="repeat-contact cases / support cases × 100",
         direction="lower_is_better", catalog_analog="CIT-08", target=20.0),
    _kpi(12, "Retry Rate", module="M3", family="Effort",
         formula="journeys with >1 attempt / journeys attempting task × 100",
         direction="lower_is_better"),
    _kpi(13, "Correction Rate", module="M4", family="Effort",
         formula="corrected submissions / submitted applications × 100",
         direction="lower_is_better"),
    _kpi(14, "Resubmission Rate", module="M4", family="Effort",
         formula="resubmitted journeys / submitted journeys × 100",
         direction="lower_is_better"),
]

# Family 3 — Search (3)
_SEARCH = [
    _kpi(15, "Search Success Rate", module="M4", family="Search",
         formula="successful searches / valid searches × 100", target=85.0),
    _kpi(16, "Zero-Result Search Rate", module="M4", family="Search",
         formula="zero-result searches / total searches × 100",
         direction="lower_is_better", target=8.0),
    _kpi(17, "Search Reformulation Rate", module="M4", family="Search",
         formula="reformulated search sequences / search sequences × 100",
         direction="lower_is_better"),
]

# Family 4 — Forms (3)
_FORMS = [
    _kpi(18, "Form Completion Rate", module="M4", family="Forms",
         formula="completed forms / form starts × 100", target=78.0),
    _kpi(19, "Field-Level Error Rate", module="M4", family="Forms",
         formula="field validation errors / field interaction attempts × 100",
         direction="lower_is_better", primary_visual="heatmap"),
    _kpi(20, "Save-and-Resume Rate", module="M4", family="Forms",
         formula="saved/resumed form journeys / form starts × 100"),
]

# Family 5 — Authentication (2)
_AUTH = [
    _kpi(21, "Authentication Success Rate", module="M4", family="Authentication",
         formula="successful authentication / authentication attempts × 100", target=95.0),
    _kpi(22, "OTP Failure Rate", module="M4", family="Authentication",
         formula="failed OTP validations / OTP attempts × 100",
         direction="lower_is_better", target=5.0),
]

# Family 6 — Payment (5)
_PAYMENT = [
    _kpi(23, "Payment Success Rate", module="M5", family="Payment",
         formula="successful payments / payment attempts × 100", target=97.0),
    _kpi(24, "Payment Failure Rate", module="M5", family="Payment",
         formula="failed payment attempts / payment attempts × 100",
         direction="lower_is_better", catalog_analog="CIT-07", target=3.0),
    _kpi(25, "Payment Retry Rate", module="M5", family="Payment",
         formula="payments with >1 attempt / payment journeys × 100",
         direction="lower_is_better"),
    _kpi(26, "Payment Reconciliation Delay", module="M5", family="Payment",
         formula="confirmation_timestamp - payment_timestamp",
         unit="hours", direction="lower_is_better", percentile=True, target=24.0),
    _kpi(27, "Payment-Induced Abandonment", module="M5", family="Payment",
         formula="abandoned-after-payment-failure journeys / failed-payment journeys × 100",
         direction="lower_is_better", related=["CJ-KPI-024", "CJ-KPI-003"]),
]

# Family 7 — Appointments (6)
_APPOINTMENT = [
    _kpi(28, "Appointment Availability Rate", module="M6", family="Appointment",
         formula="slot searches with eligible slot / valid slot searches × 100",
         catalog_analog="SRV-06", target=85.0),
    _kpi(29, "Appointment Lead Time", module="M6", family="Appointment",
         formula="appointment_datetime - booking_datetime",
         unit="days", direction="lower_is_better", percentile=True),
    _kpi(30, "Booking Conversion Rate", module="M6", family="Appointment",
         formula="confirmed bookings / slot-search journeys × 100"),
    _kpi(31, "Reschedule Rate", module="M6", family="Appointment",
         formula="rescheduled appointments / confirmed appointments × 100",
         direction="lower_is_better"),
    _kpi(32, "Cancellation Rate", module="M6", family="Appointment",
         formula="cancelled appointments / confirmed appointments × 100",
         direction="lower_is_better"),
    _kpi(33, "No-Show Rate", module="M6", family="Appointment",
         formula="no-shows / confirmed appointments × 100",
         direction="lower_is_better", catalog_analog="SRV-07", target=10.0),
]

# Family 8 — Office (3)
_OFFICE = [
    _kpi(34, "Office Waiting Time", module="M6", family="Office",
         formula="service_start - check_in", unit="min",
         direction="lower_is_better", percentile=True, catalog_analog="SRV-04"),
    _kpi(35, "Office Service Time", module="M6", family="Office",
         formula="service_end - service_start", unit="min",
         direction="lower_is_better", percentile=True),
    _kpi(36, "Office First-Time-Right Rate", module="M6", family="Office",
         formula="first-time-right office completions / office journeys × 100",
         catalog_analog="SRV-02", target=82.0),
]

# Family 9 — Support (5)
_SUPPORT = [
    _kpi(37, "Calls per 1,000 Journeys", module="M7", family="Support",
         formula="calls linked to service / journeys × 1,000", unit="per 1k",
         direction="lower_is_better"),
    _kpi(38, "First Contact Resolution", module="M7", family="Support",
         formula="first-contact resolutions / eligible support cases × 100",
         catalog_analog="CIT-08", target=70.0),
    _kpi(39, "Average Handling Time", module="M7", family="Support",
         formula="total handle time / handled contacts", unit="min",
         direction="lower_is_better", percentile=True),
    _kpi(40, "Avoidable Call Rate", module="M7", family="Support",
         formula="avoidable classified calls / classified calls × 100",
         direction="lower_is_better"),
    _kpi(41, "Self-Service Resolution Rate", module="M7", family="Support",
         formula="self-service resolutions / self-service attempts × 100", target=60.0),
]

# Family 10 — Grievances (5)
_GRIEVANCE = [
    _kpi(42, "Grievance Rate", module="M8", family="Grievance",
         formula="grievances / completed transactions × 1,000", unit="per 1k",
         direction="lower_is_better", catalog_analog="CIT-01"),
    _kpi(43, "Grievance Resolution Time", module="M8", family="Grievance",
         formula="closure_timestamp - creation_timestamp", unit="days",
         direction="lower_is_better", percentile=True, catalog_analog="CIT-02"),
    _kpi(44, "Grievance Recurrence Rate", module="M8", family="Grievance",
         formula="recurring grievance cases / resolved grievance cases × 100",
         direction="lower_is_better"),
    _kpi(45, "Complaint Severity Index", module="M8", family="Grievance",
         formula="Weighted score 0–100 (citizens affected, growth, service impact, recurrence, delay)",
         unit="score", direction="lower_is_better"),
    _kpi(46, "Complaint Spike Index", module="M8", family="Grievance",
         formula="Observed complaints vs historical baseline (standardised deviation)",
         unit="index", direction="lower_is_better"),
]

# Family 11 — Satisfaction (2)
_SATISFACTION = [
    _kpi(47, "CSAT", module="M9", family="Satisfaction",
         formula="ratings 4 or 5 / valid responses × 100",
         catalog_analog="CIT-03", target=80.0, related=["CJ-KPI-048", "CJ-KPI-057"]),
    _kpi(48, "Citizen Effort Survey Score", module="M9", family="Satisfaction",
         formula="Mean/median CES; positive/easy share", unit="score",
         direction="lower_is_better", related=["CJ-KPI-009", "CJ-KPI-047"]),
]

# Family 12 — Language (2)
_LANGUAGE = [
    _kpi(49, "Language Demand Share", module="M10", family="Language",
         formula="interactions using language / language-observable interactions × 100",
         direction="context", primary_visual="donut"),
    _kpi(50, "Language Switch Rate", module="M10", family="Language",
         formula="sessions containing language switch / multilingual-observable sessions × 100"),
]

# Family 13 — Technology (4)
_TECH = [
    _kpi(51, "Technical Error Rate", module="M12", family="Technology",
         formula="failed technical requests / total technical requests × 100",
         direction="lower_is_better", catalog_analog="SYS-02"),
    _kpi(52, "Error-Induced Abandonment", module="M12", family="Technology",
         formula="journeys abandoned after technical error / journeys with technical error × 100",
         direction="lower_is_better", related=["CJ-KPI-051", "CJ-KPI-003"]),
    _kpi(53, "Citizen-Weighted Availability", module="M12", family="Technology",
         formula="1 - affected active journey exposure / total active journey exposure",
         unit="%", target=99.5),
    _kpi(54, "Page/API Latency", module="M12", family="Technology",
         formula="P50/P75/P90/P95 latency by page, API, service, device, region, release",
         unit="ms", direction="lower_is_better", percentile=True, catalog_analog="SYS-01"),
]

# Family 14 — Cross-cutting (3)
_CROSS = [
    _kpi(55, "Journey Friction Score", module="M3", family="Experience",
         formula="Configurable 0–100 composite (abandonment, errors, retries, support, time, dissatisfaction)",
         unit="score", direction="lower_is_better", related=["CJ-KPI-003", "CJ-KPI-009"]),
    _kpi(56, "Experience Opportunity Score", module="M13", family="Experience",
         formula="citizen impact × severity × frequency × strategic value ÷ implementation effort",
         unit="score", direction="higher_is_better", primary_visual="scatter"),
    _kpi(57, "Citizen Experience Index", module="M1", family="Experience",
         formula="Leadership composite (completion, FTR, effort, CSAT, grievance, repeat contact, speed)",
         unit="score", target=75.0, related=["CJ-KPI-002", "CJ-KPI-047", "CJ-KPI-042"]),
]

# Family 15 — Data Quality (5)
_DQ = [
    _kpi(58, "Event Coverage", module="M14", family="DataQuality",
         formula="valid instrumented required events / required event catalogue × 100",
         target=95.0, dq_dep="event_catalogue"),
    _kpi(59, "Journey Linking Rate", module="M14", family="DataQuality",
         formula="successfully linked eligible interactions / eligible interactions × 100",
         target=92.0, dq_dep="journey_id_stitch"),
    _kpi(60, "Missing Event Rate", module="M14", family="DataQuality",
         formula="missing expected events / expected events × 100",
         direction="lower_is_better", catalog_analog="DQA-07"),
    _kpi(61, "Duplicate Event Rate", module="M14", family="DataQuality",
         formula="duplicate events / ingested events × 100",
         direction="lower_is_better"),
    _kpi(62, "Classification Confidence", module="M14", family="DataQuality",
         formula="NLP model confidence; precision/recall/F1 where labels exist",
         unit="score", target=85.0, dq_dep="nlp_validation"),
]

CJ_METRIC_CATALOG: dict[str, dict] = {
    rec["id"]: rec
    for group in (
        _JOURNEY, _EFFORT, _SEARCH, _FORMS, _AUTH, _PAYMENT, _APPOINTMENT,
        _OFFICE, _SUPPORT, _GRIEVANCE, _SATISFACTION, _LANGUAGE, _TECH,
        _CROSS, _DQ,
    )
    for rec in group
}


def cj_known_ids() -> list[str]:
    return sorted(CJ_METRIC_CATALOG)


def is_cj_known(kpi_id: str) -> bool:
    return kpi_id in CJ_METRIC_CATALOG


def get_cj_metric(kpi_id: str) -> dict:
    if kpi_id not in CJ_METRIC_CATALOG:
        raise KeyError(kpi_id)
    rec = dict(CJ_METRIC_CATALOG[kpi_id])
    rec["status_thresholds"] = STATUS_RULES.get(rec["direction"])
    rec["integration_status"] = "registry"
    return rec


def list_cj_metrics(*, module: str | None = None, family: str | None = None, q: str | None = None) -> list[dict]:
    rows = []
    for kid in cj_known_ids():
        rec = get_cj_metric(kid)
        if module and rec["module_id"] != module:
            continue
        if family and rec["family"] != family:
            continue
        if q:
            hay = f"{kid} {rec['name']} {rec['formula']}".lower()
            if q.lower() not in hay:
                continue
        rows.append({
            "id": kid,
            "name": rec["name"],
            "family": rec["family"],
            "module_id": rec["module_id"],
            "module_name": rec["module_name"],
            "unit": rec["unit"],
            "direction": rec["direction"],
            "catalog_analog": rec.get("catalog_analog"),
            "target": rec.get("target"),
        })
    return rows
