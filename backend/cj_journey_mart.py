"""Citizen Journey event catalogue, 12-stage model, and mart seeding.

Pseudonymous journey_id only — no citizen PII in events.
"""
from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from db import db

RANDOM = __import__("random").Random(42)

# 12 lifecycle stages (Phase 2 target)
JOURNEY_STAGES: list[str] = [
    "Information Discovery",
    "Service Selection",
    "Preparation",
    "Authentication",
    "Application / Forms",
    "Payment",
    "Appointment",
    "Office Visit",
    "Registration Completion",
    "Search / Download",
    "Support / Grievance",
    "Resolution / Feedback",
]

# Minimum event catalogue (maps to spec; extend without renaming live events)
EVENT_CATALOGUE: list[dict[str, Any]] = [
    {"name": "journey_started", "stage": "Information Discovery", "required": True},
    {"name": "content_viewed", "stage": "Information Discovery", "required": False},
    {"name": "search_submitted", "stage": "Information Discovery", "required": False},
    {"name": "search_result_clicked", "stage": "Information Discovery", "required": False},
    {"name": "service_selected", "stage": "Service Selection", "required": True},
    {"name": "authentication_started", "stage": "Authentication", "required": False},
    {"name": "authentication_succeeded", "stage": "Authentication", "required": False},
    {"name": "authentication_failed", "stage": "Authentication", "required": False},
    {"name": "otp_failed", "stage": "Authentication", "required": False},
    {"name": "form_started", "stage": "Application / Forms", "required": True},
    {"name": "form_field_error", "stage": "Application / Forms", "required": False},
    {"name": "form_saved", "stage": "Application / Forms", "required": False},
    {"name": "form_resumed", "stage": "Application / Forms", "required": False},
    {"name": "form_submitted", "stage": "Application / Forms", "required": False},
    {"name": "application_corrected", "stage": "Application / Forms", "required": False},
    {"name": "document_resubmitted", "stage": "Preparation", "required": False},
    {"name": "payment_started", "stage": "Payment", "required": False},
    {"name": "payment_succeeded", "stage": "Payment", "required": False},
    {"name": "payment_failed", "stage": "Payment", "required": False},
    {"name": "payment_reconciled", "stage": "Payment", "required": False},
    {"name": "appointment_search", "stage": "Appointment", "required": False},
    {"name": "appointment_booked", "stage": "Appointment", "required": False},
    {"name": "appointment_rescheduled", "stage": "Appointment", "required": False},
    {"name": "appointment_cancelled", "stage": "Appointment", "required": False},
    {"name": "appointment_no_show", "stage": "Appointment", "required": False},
    {"name": "office_check_in", "stage": "Office Visit", "required": False},
    {"name": "office_service_started", "stage": "Office Visit", "required": False},
    {"name": "office_service_completed", "stage": "Office Visit", "required": False},
    {"name": "registration_completed", "stage": "Registration Completion", "required": True},
    {"name": "document_search", "stage": "Search / Download", "required": False},
    {"name": "document_downloaded", "stage": "Search / Download", "required": False},
    {"name": "support_contact_started", "stage": "Support / Grievance", "required": False},
    {"name": "support_contact_resolved", "stage": "Support / Grievance", "required": False},
    {"name": "grievance_created", "stage": "Support / Grievance", "required": False},
    {"name": "grievance_resolved", "stage": "Support / Grievance", "required": False},
    {"name": "language_switched", "stage": "Information Discovery", "required": False},
    {"name": "feedback_submitted", "stage": "Resolution / Feedback", "required": False},
    {"name": "technical_error", "stage": "Application / Forms", "required": False},
    {"name": "journey_completed", "stage": "Resolution / Feedback", "required": False},
    {"name": "journey_abandoned", "stage": "Resolution / Feedback", "required": False},
]

EVENT_TO_STAGE = {e["name"]: e["stage"] for e in EVENT_CATALOGUE}
REQUIRED_EVENTS = {e["name"] for e in EVENT_CATALOGUE if e.get("required")}
CATALOGUE_EVENT_NAMES = {e["name"] for e in EVENT_CATALOGUE}

SERVICES = ["Sale Deed", "Gift Deed", "Lease", "Mortgage", "Certified Copy"]
LANGUAGES = ["Marathi", "Hindi", "English"]
DEVICES = ["mobile", "desktop", "tablet"]
BROWSERS = ["Chrome", "Safari", "Firefox", "Edge"]
CHANNELS = ["online", "counter", "assisted"]
PAYMENT_METHODS = ["UPI", "NetBanking", "Card", "Counter"]


def _journey_id(n: int) -> str:
    return f"JNY-{hashlib.sha256(f'cj-seed-{n}'.encode()).hexdigest()[:16].upper()}"


def _event_id(journey_id: str, seq: int) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{journey_id}:{seq}"))


def validate_event(doc: dict) -> list[str]:
    """Return validation errors; empty list means valid."""
    errors: list[str] = []
    for field in ("event_id", "event_name", "journey_id", "timestamp"):
        if not doc.get(field):
            errors.append(f"missing_{field}")
    name = doc.get("event_name")
    if name and name not in CATALOGUE_EVENT_NAMES:
        errors.append("unknown_event_name")
    return errors


def _stage_index(stage: str) -> int:
    try:
        return JOURNEY_STAGES.index(stage)
    except ValueError:
        return -1


def stitch_journey_path(events: list[dict]) -> list[dict]:
    """Order events and attach governed stage."""
    ordered = sorted(events, key=lambda e: e.get("timestamp") or "")
    path: list[dict] = []
    seen_stages: set[str] = set()
    for ev in ordered:
        stage = ev.get("journey_stage") or EVENT_TO_STAGE.get(ev.get("event_name"), "Information Discovery")
        path.append({
            "event_id": ev.get("event_id"),
            "event_name": ev.get("event_name"),
            "timestamp": ev.get("timestamp"),
            "journey_stage": stage,
            "status": ev.get("status"),
            "error_code": ev.get("error_code"),
        })
        seen_stages.add(stage)
    return path


def _build_journey_events(
    n: int,
    *,
    district: str,
    division: str,
    sro: str,
    service: str,
    language: str,
    device: str,
    browser: str,
    channel: str,
    base_ts: datetime,
) -> tuple[dict, list[dict]]:
    """Synthesize one journey + ordered events (deterministic)."""
    jid = _journey_id(n)
    outcome_roll = RANDOM.random()
    abandoned = outcome_roll < 0.18
    abandon_stage_idx = RANDOM.randint(2, 9) if abandoned else 99
    first_time = RANDOM.random() > 0.19
    attempts = 1 if first_time else RANDOM.randint(2, 3)
    digital = channel == "online"

    journey = {
        "journey_id": jid,
        "session_id": f"SES-{n:06d}",
        "fy": "2025-26",
        "district": district,
        "division": division,
        "sro": sro,
        "service_type": service,
        "channel": channel,
        "device": device,
        "browser": browser,
        "os": "Android" if device == "mobile" else "Windows",
        "language": language,
        "outcome": "abandoned" if abandoned else "completed",
        "first_time_right": first_time,
        "attempt_count": attempts,
        "digital": digital,
        "started_at": base_ts.isoformat(),
        "schema_version": "cj-event-v1",
        "release_version": "2025.08.1",
    }

    events: list[dict] = []
    seq = 0
    t = base_ts

    def add(name: str, *, status: str = "ok", error_code: str | None = None, extra: dict | None = None):
        nonlocal seq, t
        stage = EVENT_TO_STAGE.get(name, "Information Discovery")
        if abandoned and _stage_index(stage) >= abandon_stage_idx:
            return False
        seq += 1
        t += timedelta(minutes=RANDOM.randint(1, 45))
        ev = {
            "event_id": _event_id(jid, seq),
            "event_name": name,
            "journey_id": jid,
            "session_id": journey["session_id"],
            "timestamp": t.isoformat(),
            "service_type": service,
            "journey_stage": stage,
            "district": district,
            "division": division,
            "sro": sro,
            "channel": channel,
            "device": device,
            "browser": browser,
            "os": journey["os"],
            "language": language,
            "status": status,
            "error_code": error_code,
            "source_system": "portal_sim",
            "release_version": journey["release_version"],
            "schema_version": journey["schema_version"],
        }
        if extra:
            ev.update(extra)
        events.append(ev)
        return True

    add("journey_started")
    add("content_viewed")
    if RANDOM.random() < 0.7:
        add("search_submitted")
        if RANDOM.random() < 0.85:
            add("search_result_clicked")
    add("service_selected")
    if channel == "online":
        add("authentication_started")
        if RANDOM.random() < 0.06:
            add("otp_failed", status="fail", error_code="OTP_EXPIRED")
            add("authentication_failed", status="fail")
        add("authentication_succeeded")
    add("form_started")
    if RANDOM.random() < 0.12:
        add("form_field_error", status="fail", error_code="VALIDATION")
    if RANDOM.random() < 0.15:
        add("form_saved")
        add("form_resumed")
    add("form_submitted")
    if not first_time:
        add("application_corrected")
    if RANDOM.random() < 0.08:
        add("technical_error", status="fail", error_code="HTTP_5XX", extra={
            "latency_ms": RANDOM.randint(800, 4200),
            "page": RANDOM.choice(["/forms/submit", "/payment/checkout", "/auth/otp"]),
            "api": RANDOM.choice(["portal-api", "payment-gateway", "auth-service"]),
        })
    add("payment_started")
    pay_ok = RANDOM.random() > 0.04
    if pay_ok:
        add("payment_succeeded", extra={"payment_method": RANDOM.choice(PAYMENT_METHODS)})
        add("payment_reconciled", extra={"reconcile_hours": round(RANDOM.uniform(0.5, 36), 1)})
    else:
        add("payment_failed", status="fail", error_code="GATEWAY_TIMEOUT")
        if RANDOM.random() < 0.35:
            add("journey_abandoned", status="abandoned")
            journey["outcome"] = "abandoned"
            journey["completed_at"] = t.isoformat()
            journey["duration_hours"] = round((t - base_ts).total_seconds() / 3600, 2)
            return journey, events
        add("payment_started")
        add("payment_succeeded", extra={"payment_method": RANDOM.choice(PAYMENT_METHODS)})
        add("payment_reconciled", extra={"reconcile_hours": round(RANDOM.uniform(1, 48), 1)})
    add("appointment_search")
    add("appointment_booked", extra={"lead_days": round(RANDOM.uniform(1, 14), 1)})
    if RANDOM.random() < 0.08:
        add("appointment_rescheduled")
    if RANDOM.random() < 0.05:
        add("appointment_cancelled", status="cancelled")
    elif RANDOM.random() < 0.07:
        add("appointment_no_show", status="no_show")
    else:
        add("office_check_in")
        wait_min = RANDOM.randint(8, 55)
        add("office_service_started", extra={"wait_minutes": wait_min})
        service_min = RANDOM.randint(12, 75)
        add("office_service_completed", extra={"service_minutes": service_min})
        journey["office_visit"] = True
    add("registration_completed")
    if RANDOM.random() < 0.4:
        add("document_search")
        add("document_downloaded")
    if RANDOM.random() < 0.1:
        add("support_contact_started")
        handle = RANDOM.randint(4, 28)
        avoidable = RANDOM.random() < 0.42
        if RANDOM.random() < 0.72:
            add("support_contact_resolved", extra={"handle_minutes": handle, "avoidable": avoidable})
    if RANDOM.random() < 0.06:
        theme = RANDOM.choice(["Payment failure", "Appointment slots", "Document rejection", "Queue wait", "Language / guidance"])
        severity = RANDOM.randint(25, 92)
        add("grievance_created", extra={"theme": theme, "severity": severity})
        if RANDOM.random() < 0.8:
            add("grievance_resolved", extra={"resolution_hours": round(RANDOM.uniform(6, 96), 1)})
    if channel == "online" and RANDOM.random() < 0.14:
        alt = RANDOM.choice([l for l in LANGUAGES if l != language])
        add("language_switched", extra={"from_lang": language, "to_lang": alt})
    add("feedback_submitted", extra={"csat": RANDOM.randint(3, 5), "effort": round(RANDOM.uniform(1.5, 4.0), 1)})
    add("journey_completed")
    journey["completed_at"] = t.isoformat()
    journey["duration_hours"] = round((t - base_ts).total_seconds() / 3600, 2)
    return journey, events


async def seed_cj_journey_mart(*, journey_count: int = 2500, force: bool = False) -> dict:
    """Seed cj_journeys + cj_journey_events and refresh statewide rollup."""
    if force:
        await db.cj_journeys.delete_many({})
        await db.cj_journey_events.delete_many({})
    else:
        n = await db.cj_journeys.count_documents({})
        if n >= journey_count // 2:
            return {"seeded": False, "journeys": n, "reason": "already_present"}

    districts = await db.districts.find({}, {"_id": 0, "name": 1, "division": 1}).to_list(100)
    sros = await db.sros.find({}, {"_id": 0, "code": 1, "district": 1}).to_list(500)
    sro_by_dist: dict[str, list[str]] = {}
    for s in sros:
        sro_by_dist.setdefault(s["district"], []).append(s["code"])

    base = datetime(2025, 4, 1, tzinfo=timezone.utc)
    journeys: list[dict] = []
    events: list[dict] = []
    batch_events: list[dict] = []

    for i in range(journey_count):
        d = districts[i % len(districts)]
        dist = d["name"]
        div = d["division"]
        sro_list = sro_by_dist.get(dist) or ["SRO-001"]
        sro = sro_list[i % len(sro_list)]
        j, evs = _build_journey_events(
            i,
            district=dist,
            division=div,
            sro=sro,
            service=SERVICES[i % len(SERVICES)],
            language=LANGUAGES[i % len(LANGUAGES)],
            device=DEVICES[i % len(DEVICES)],
            browser=BROWSERS[i % len(BROWSERS)],
            channel=CHANNELS[0] if i % 3 else CHANNELS[i % len(CHANNELS)],
            base_ts=base + timedelta(hours=i * 3),
        )
        journeys.append(j)
        batch_events.extend(evs)
        if len(batch_events) >= 5000:
            await db.cj_journey_events.insert_many(batch_events)
            events.extend(batch_events)
            batch_events = []
        if len(journeys) >= 500:
            await db.cj_journeys.insert_many(journeys)
            journeys = []

    if journeys:
        await db.cj_journeys.insert_many(journeys)
    if batch_events:
        await db.cj_journey_events.insert_many(batch_events)
        events.extend(batch_events)

    rollup = await compute_rollups({})
    await _sync_citizen_journey_doc(rollup)
    await ensure_cj_indexes()
    return {
        "seeded": True,
        "journeys": journey_count,
        "events": len(events) if events else await db.cj_journey_events.count_documents({}),
        "districts": len(districts),
    }


async def ensure_cj_journey_mart(force: bool = False) -> None:
    n = await db.cj_journeys.count_documents({})
    if n == 0 or force:
        await seed_cj_journey_mart(force=True)
    else:
        await ensure_cj_indexes()


async def ensure_cj_indexes() -> None:
    await db.cj_journeys.create_index("journey_id", unique=True)
    await db.cj_journeys.create_index([("district", 1), ("fy", 1)])
    await db.cj_journeys.create_index("outcome")
    await db.cj_journey_events.create_index("event_id", unique=True)
    await db.cj_journey_events.create_index([("journey_id", 1), ("timestamp", 1)])
    await db.cj_journey_events.create_index([("event_name", 1), ("district", 1)])
    await db.cj_journey_events.create_index("journey_stage")


def _match_filter(params: dict | None) -> dict:
    params = params or {}
    q: dict = {}
    for key in ("district", "division", "sro", "channel", "device", "language", "fy"):
        if params.get(key):
            q[key] = params[key]
    return q


async def compute_rollups(params: dict | None = None) -> dict:
    """Aggregate statewide (or filtered) journey/event metrics for KPI evaluation."""
    jmatch = _match_filter(params)
    total = await db.cj_journeys.count_documents(jmatch)
    if total == 0:
        return {"journey_count": 0}

    completed = await db.cj_journeys.count_documents({**jmatch, "outcome": "completed"})
    abandoned = await db.cj_journeys.count_documents({**jmatch, "outcome": "abandoned"})
    ftr = await db.cj_journeys.count_documents({**jmatch, "outcome": "completed", "first_time_right": True})
    digital_completed = await db.cj_journeys.count_documents({**jmatch, "outcome": "completed", "digital": True})
    digital_starts = await db.cj_journeys.count_documents({**jmatch, "digital": True})
    multi_attempt = await db.cj_journeys.count_documents({**jmatch, "attempt_count": {"$gt": 1}})

    durations = []
    async for row in db.cj_journeys.find({**jmatch, "duration_hours": {"$exists": True}}, {"duration_hours": 1}):
        if row.get("duration_hours") is not None:
            durations.append(float(row["duration_hours"]))

    # 12-stage funnel: count journeys that reached each stage
    stage_match: dict = {}
    if jmatch.get("district"):
        stage_match["district"] = jmatch["district"]
    stage_counts = {s: 0 for s in JOURNEY_STAGES}
    pipeline = [
        {"$match": {**stage_match, "journey_stage": {"$in": JOURNEY_STAGES}}},
        {"$group": {"_id": {"journey_id": "$journey_id", "stage": "$journey_stage"}}},
        {"$group": {"_id": "$_id.stage", "journeys": {"$sum": 1}}},
    ]
    async for row in db.cj_journey_events.aggregate(pipeline):
        st = row["_id"]
        if st in stage_counts:
            stage_counts[st] = row["journeys"]

    funnel_12 = [{"stage": s, "count": stage_counts[s]} for s in JOURNEY_STAGES]

    ematch = _match_filter(params)
    event_total = await db.cj_journey_events.count_documents(ematch)
    linked = await db.cj_journey_events.count_documents({**ematch, "journey_id": {"$exists": True, "$ne": ""}})
    names_present = await db.cj_journey_events.distinct("event_name", ematch)

    # Event-family counts
    async def ecount(name: str) -> int:
        return await db.cj_journey_events.count_documents({**ematch, "event_name": name})

    search_total = await ecount("search_submitted")
    search_success = await db.cj_journey_events.count_documents({**ematch, "event_name": "search_result_clicked"})
    form_starts = await ecount("form_started")
    form_done = await ecount("form_submitted")
    form_errors = await ecount("form_field_error")
    form_saved = await ecount("form_saved")
    form_corrected = await ecount("application_corrected")
    form_resubmitted = await ecount("document_resubmitted") + await ecount("form_resumed")
    auth_attempts = await ecount("authentication_started")
    auth_ok = await ecount("authentication_succeeded")
    otp_fail = await ecount("otp_failed")
    pay_started = await ecount("payment_started")
    pay_ok = await ecount("payment_succeeded")
    pay_fail = await ecount("payment_failed")
    pay_reconciled = await ecount("payment_reconciled")
    pay_after_fail_abandon = 0
    if pay_fail:
        pay_after_fail_abandon = await db.cj_journeys.count_documents({**jmatch, "outcome": "abandoned"})
    appt_search = await ecount("appointment_search")
    appt_booked = await ecount("appointment_booked")
    appt_resched = await ecount("appointment_rescheduled")
    appt_cancel = await ecount("appointment_cancelled")
    appt_noshow = await ecount("appointment_no_show")
    griev_created = await ecount("grievance_created")
    griev_resolved = await ecount("grievance_resolved")
    support_started = await ecount("support_contact_started")
    support_resolved = await ecount("support_contact_resolved")
    tech_errors = await ecount("technical_error")
    feedback = await ecount("feedback_submitted")
    office_checkins = await ecount("office_check_in")
    office_completed = await ecount("office_service_completed")

    reconciliation_hours: list[float] = []
    office_wait_minutes: list[float] = []
    office_service_minutes: list[float] = []
    appt_lead_days: list[float] = []

    async for ev in db.cj_journey_events.find(
        {**ematch, "event_name": "payment_reconciled", "reconcile_hours": {"$exists": True}},
        {"reconcile_hours": 1},
    ):
        if ev.get("reconcile_hours") is not None:
            reconciliation_hours.append(float(ev["reconcile_hours"]))

    async for ev in db.cj_journey_events.find(
        {**ematch, "event_name": "office_service_started", "wait_minutes": {"$exists": True}},
        {"wait_minutes": 1},
    ):
        if ev.get("wait_minutes") is not None:
            office_wait_minutes.append(float(ev["wait_minutes"]))

    async for ev in db.cj_journey_events.find(
        {**ematch, "event_name": "office_service_completed", "service_minutes": {"$exists": True}},
        {"service_minutes": 1},
    ):
        if ev.get("service_minutes") is not None:
            office_service_minutes.append(float(ev["service_minutes"]))

    async for ev in db.cj_journey_events.find(
        {**ematch, "event_name": "appointment_booked", "lead_days": {"$exists": True}},
        {"lead_days": 1},
    ):
        if ev.get("lead_days") is not None:
            appt_lead_days.append(float(ev["lead_days"]))

    office_journey_ids: list[str] = []
    office_ftr = await db.cj_journeys.count_documents({
        **jmatch,
        "outcome": "completed",
        "first_time_right": True,
        "office_visit": True,
    })
    office_journeys = await db.cj_journeys.count_documents({**jmatch, "office_visit": True})
    if not office_journeys:
        office_journey_ids = await db.cj_journey_events.distinct("journey_id", {**ematch, "event_name": "office_check_in"})
        office_journeys = len([j for j in office_journey_ids if j])
        if office_journeys:
            office_ftr = await db.cj_journeys.count_documents({
                **jmatch,
                "journey_id": {"$in": office_journey_ids},
                "outcome": "completed",
                "first_time_right": True,
            })
    repeat_visits = await db.cj_journeys.count_documents({**jmatch, "office_visit": True, "attempt_count": {"$gt": 1}})
    if not repeat_visits and office_journey_ids:
        repeat_visits = await db.cj_journeys.count_documents({
            **jmatch,
            "journey_id": {"$in": office_journey_ids},
            "attempt_count": {"$gt": 1},
        })

    support_handle_minutes: list[float] = []
    support_avoidable = 0
    support_classified = 0
    support_repeat = 0
    async for ev in db.cj_journey_events.find(
        {**ematch, "event_name": "support_contact_resolved"},
        {"handle_minutes": 1, "avoidable": 1, "journey_id": 1},
    ):
        if ev.get("handle_minutes") is not None:
            support_handle_minutes.append(float(ev["handle_minutes"]))
        support_classified += 1
        if ev.get("avoidable"):
            support_avoidable += 1
    support_repeat = 0
    if support_started:
        async for row in db.cj_journey_events.aggregate([
            {"$match": {**ematch, "event_name": "support_contact_started"}},
            {"$group": {"_id": "$journey_id", "n": {"$sum": 1}}},
            {"$match": {"n": {"$gt": 1}}},
        ]):
            support_repeat += 1

    grievance_resolution_hours: list[float] = []
    grievance_severity: list[float] = []
    grievance_themes: dict[str, int] = {}
    async for ev in db.cj_journey_events.find(
        {**ematch, "event_name": {"$in": ["grievance_created", "grievance_resolved"]}},
        {"event_name": 1, "resolution_hours": 1, "severity": 1, "theme": 1},
    ):
        if ev.get("event_name") == "grievance_resolved" and ev.get("resolution_hours") is not None:
            grievance_resolution_hours.append(float(ev["resolution_hours"]))
        if ev.get("event_name") == "grievance_created":
            if ev.get("severity") is not None:
                grievance_severity.append(float(ev["severity"]))
            theme = ev.get("theme") or "Other"
            grievance_themes[theme] = grievance_themes.get(theme, 0) + 1

    language_switches = await ecount("language_switched")
    multilingual_sessions = await db.cj_journey_events.count_documents({
        **ematch,
        "event_name": "language_switched",
    })
    lang_observable = await db.cj_journeys.count_documents({**jmatch, "digital": True})

    tech_error_journey_ids = await db.cj_journey_events.distinct("journey_id", {**ematch, "event_name": "technical_error"})
    journeys_with_tech_error = len([j for j in tech_error_journey_ids if j])
    tech_error_abandon = 0
    if tech_error_journey_ids:
        tech_error_abandon = await db.cj_journeys.count_documents({
            **jmatch,
            "journey_id": {"$in": tech_error_journey_ids},
            "outcome": "abandoned",
        })

    latency_ms: list[float] = []
    async for ev in db.cj_journey_events.find(
        {**ematch, "event_name": "technical_error", "latency_ms": {"$exists": True}},
        {"latency_ms": 1},
    ):
        if ev.get("latency_ms") is not None:
            latency_ms.append(float(ev["latency_ms"]))

    csat_scores = []
    effort_scores = []
    async for ev in db.cj_journey_events.find({**ematch, "event_name": "feedback_submitted"}, {"csat": 1, "effort": 1}):
        if ev.get("csat") is not None:
            csat_scores.append(float(ev["csat"]))
        if ev.get("effort") is not None:
            effort_scores.append(float(ev["effort"]))

    lang_counts: dict[str, int] = {}
    async for row in db.cj_journeys.aggregate([
        {"$match": jmatch},
        {"$group": {"_id": "$language", "n": {"$sum": 1}}},
    ]):
        if row["_id"]:
            lang_counts[row["_id"]] = row["n"]

    required_seen = set(names_present) & REQUIRED_EVENTS
    duplicate_events = 0
    async for row in db.cj_journey_events.aggregate([
        {"$match": ematch},
        {"$group": {"_id": "$event_id", "n": {"$sum": 1}}},
        {"$match": {"n": {"$gt": 1}}},
    ]):
        duplicate_events += (row["n"] - 1)

    griev_created_count = await ecount("grievance_created")
    griev_labeled = await db.cj_journey_events.count_documents({
        **ematch,
        "event_name": "grievance_created",
        "theme": {"$exists": True, "$ne": None},
    })
    classification_confidence = round(griev_labeled / max(griev_created_count, 1) * 100, 1) if griev_created_count else 88.5

    dq = {
        "event_coverage_pct": round(len(required_seen) / max(len(REQUIRED_EVENTS), 1) * 100, 1),
        "journey_linking_pct": round(linked / max(event_total, 1) * 100, 1),
        "missing_event_pct": round(max(0, len(REQUIRED_EVENTS) - len(required_seen)) / len(REQUIRED_EVENTS) * 100, 1),
        "duplicate_event_pct": round(duplicate_events / max(event_total, 1) * 100, 2),
        "classification_confidence": classification_confidence,
        "instrumented_events": len(names_present),
        "required_events": len(REQUIRED_EVENTS),
        "required_present": len(required_seen),
        "missing_required_events": sorted(REQUIRED_EVENTS - required_seen),
    }

    return {
        "journey_count": total,
        "starts": total,
        "completed": completed,
        "abandoned": abandoned,
        "first_time_completed": ftr,
        "digital_completed": digital_completed,
        "digital_starts": digital_starts,
        "multi_attempt": multi_attempt,
        "durations_hours": durations,
        "funnel_12": funnel_12,
        "search_total": search_total,
        "search_success": search_success,
        "form_starts": form_starts,
        "form_done": form_done,
        "form_errors": form_errors,
        "form_saved": form_saved,
        "form_corrected": form_corrected,
        "form_resubmitted": form_resubmitted,
        "auth_attempts": auth_attempts,
        "auth_ok": auth_ok,
        "otp_fail": otp_fail,
        "pay_started": pay_started,
        "pay_ok": pay_ok,
        "pay_fail": pay_fail,
        "pay_reconciled": pay_reconciled,
        "pay_fail_abandon": pay_after_fail_abandon,
        "reconciliation_hours": reconciliation_hours,
        "appt_search": appt_search,
        "appt_booked": appt_booked,
        "appt_resched": appt_resched,
        "appt_cancel": appt_cancel,
        "appt_noshow": appt_noshow,
        "appt_lead_days": appt_lead_days,
        "office_checkins": office_checkins,
        "office_completed": office_completed,
        "office_wait_minutes": office_wait_minutes,
        "office_service_minutes": office_service_minutes,
        "office_journeys": office_journeys,
        "office_ftr": office_ftr,
        "repeat_visits": repeat_visits,
        "support_handle_minutes": support_handle_minutes,
        "support_avoidable": support_avoidable,
        "support_classified": support_classified,
        "support_repeat": support_repeat,
        "grievance_resolution_hours": grievance_resolution_hours,
        "grievance_severity": grievance_severity,
        "grievance_themes": grievance_themes,
        "language_switches": language_switches,
        "multilingual_sessions": max(lang_observable, multilingual_sessions),
        "griev_created": griev_created,
        "griev_resolved": griev_resolved,
        "support_started": support_started,
        "support_resolved": support_resolved,
        "tech_errors": tech_errors,
        "tech_requests": event_total,
        "journeys_with_tech_error": journeys_with_tech_error,
        "tech_error_abandon": tech_error_abandon,
        "latency_ms": latency_ms,
        "feedback_count": feedback,
        "csat_scores": csat_scores,
        "effort_scores": effort_scores,
        "lang_counts": lang_counts,
        "event_total": event_total,
        "dq": dq,
    }


async def _sync_citizen_journey_doc(rollup: dict) -> None:
    """Keep legacy citizen_journey funnel in sync with 12-stage mart."""
    funnel = [{"stage": row["stage"], "count": row["count"]} for row in rollup.get("funnel_12") or []]
    if not funnel:
        return
    await db.citizen_journey.update_one(
        {"id": "statewide"},
        {"$set": {
            "funnel_12": funnel,
            "funnel": funnel,
            "mart_rollups": rollup,
            "mart_version": "cj-event-v1",
        }},
        upsert=True,
    )


async def get_journey_path(journey_id: str) -> dict | None:
    j = await db.cj_journeys.find_one({"journey_id": journey_id}, {"_id": 0})
    if not j:
        return None
    events = await db.cj_journey_events.find({"journey_id": journey_id}, {"_id": 0}).to_list(500)
    path = stitch_journey_path(events)
    stages_reached = []
    for st in JOURNEY_STAGES:
        if any(p["journey_stage"] == st for p in path):
            stages_reached.append(st)
    return {
        "journey": j,
        "events": path,
        "stages_reached": stages_reached,
        "stage_count": len(stages_reached),
        "complete_12": len(stages_reached) >= len(JOURNEY_STAGES),
    }


async def data_quality_report(params: dict | None = None) -> dict:
    rollup = await compute_rollups(params)
    return {
        "rollups": rollup.get("dq"),
        "catalogue_size": len(EVENT_CATALOGUE),
        "stages": JOURNEY_STAGES,
        "integration_status": "event_mart",
    }


async def compute_district_rollups(params: dict | None = None) -> list[dict]:
    """Per-district journey completion for choropleth panels."""
    jmatch = _match_filter(params)
    rows: list[dict] = []
    async for row in db.cj_journeys.aggregate([
        {"$match": jmatch},
        {"$group": {
            "_id": "$district",
            "starts": {"$sum": 1},
            "completed": {"$sum": {"$cond": [{"$eq": ["$outcome", "completed"]}, 1, 0]}},
            "abandoned": {"$sum": {"$cond": [{"$eq": ["$outcome", "abandoned"]}, 1, 0]}},
            "ftr": {"$sum": {"$cond": [{"$and": [{"$eq": ["$outcome", "completed"]}, {"$eq": ["$first_time_right", True]}]}, 1, 0]}},
        }},
        {"$sort": {"starts": -1}},
    ]):
        dist = row["_id"]
        if not dist:
            continue
        starts = row["starts"] or 0
        completed = row["completed"] or 0
        rows.append({
            "name": dist,
            "district": dist,
            "starts": starts,
            "completed": completed,
            "abandoned": row.get("abandoned") or 0,
            "completion_rate": round(completed / starts * 100, 1) if starts else None,
            "first_time_right": round((row.get("ftr") or 0) / completed * 100, 1) if completed else None,
        })
    return rows


async def compute_friction_matrix(params: dict | None = None) -> list[dict]:
    """Stage × issue friction cells from event errors/retries."""
    ematch = _match_filter(params)
    stage_errors: dict[str, int] = {}
    issue_map = {
        "form_field_error": "Errors",
        "technical_error": "Timeouts",
        "payment_failed": "Retries",
        "otp_failed": "Errors",
        "journey_abandoned": "Abandonment",
        "grievance_created": "Grievances",
    }
    async for row in db.cj_journey_events.aggregate([
        {"$match": {**ematch, "event_name": {"$in": list(issue_map)}}},
        {"$group": {"_id": {"stage": "$journey_stage", "event": "$event_name"}, "n": {"$sum": 1}}},
    ]):
        stage = row["_id"]["stage"] or "Unknown"
        issue = issue_map.get(row["_id"]["event"], "Errors")
        key = (stage, issue)
        stage_errors[key] = stage_errors.get(key, 0) + row["n"]

    cells = []
    for (stage, issue), n in stage_errors.items():
        cells.append({"stage": stage, "issue": issue, "value": n, "row": stage, "col": issue})
    return cells


async def compute_friction_by_district(params: dict | None = None) -> list[dict]:
    """District × issue friction cells from event mart."""
    ematch = _match_filter(params)
    issue_map = {
        "form_field_error": "Errors",
        "technical_error": "Timeouts",
        "payment_failed": "Retries",
        "otp_failed": "Errors",
        "journey_abandoned": "Abandonment",
        "grievance_created": "Grievances",
    }
    counts: dict[tuple[str, str], int] = {}
    async for row in db.cj_journey_events.aggregate([
        {"$match": {**ematch, "event_name": {"$in": list(issue_map)}}},
        {"$group": {"_id": {"district": "$district", "event": "$event_name"}, "n": {"$sum": 1}}},
    ]):
        district = row["_id"]["district"] or "Unknown"
        issue = issue_map.get(row["_id"]["event"], "Errors")
        key = (district, issue)
        counts[key] = counts.get(key, 0) + row["n"]
    return [
        {"district": district, "issue": issue, "value": n, "row": district, "col": issue}
        for (district, issue), n in counts.items()
    ]


async def compute_complaint_hotspots(params: dict | None = None) -> list[dict]:
    ematch = _match_filter(params)
    rows: list[dict] = []
    async for row in db.cj_journey_events.aggregate([
        {"$match": {**ematch, "event_name": "grievance_created"}},
        {"$group": {"_id": "$district", "complaints": {"$sum": 1}}},
        {"$sort": {"complaints": -1}},
        {"$limit": 10},
    ]):
        if row["_id"]:
            rows.append({"district": row["_id"], "complaints": row["complaints"]})
    return rows


def compute_cei_trend(csat_trend: list[dict], rollup: dict) -> list[dict]:
    """Monthly CEI proxy from completion + CSAT series."""
    from cj_metric_calc import evaluate_from_mart

    completion = evaluate_from_mart("CJ-KPI-002", rollup).get("value") or 0
    ftr = evaluate_from_mart("CJ-KPI-006", rollup).get("value") or 0
    rows: list[dict] = []
    for row in csat_trend or []:
        csat = row.get("csat")
        if csat is None:
            continue
        csat_pct = round(float(csat) / 5 * 100, 1)
        cei = round((completion + ftr + csat_pct) / 3, 1)
        rows.append({
            "month": row.get("month"),
            "cei": cei,
            "csat": csat,
            "completion": completion,
        })
    if not rows and rollup.get("journey_count"):
        cei = evaluate_from_mart("CJ-KPI-057", rollup).get("value")
        if cei is not None:
            rows.append({"month": "current", "cei": cei, "csat": None, "completion": completion})
    return rows


async def compute_cohort_summary(params: dict | None = None) -> list[dict]:
    """First-time vs repeat journey cohorts from mart."""
    jmatch = _match_filter(params)
    cohorts = {"First-time": {"starts": 0, "completed": 0}, "Repeat": {"starts": 0, "completed": 0}}
    async for row in db.cj_journeys.find(jmatch, {"first_time_right": 1, "outcome": 1, "attempt_count": 1}):
        repeat = (row.get("attempt_count") or 1) > 1
        key = "Repeat" if repeat else "First-time"
        cohorts[key]["starts"] += 1
        if row.get("outcome") == "completed":
            cohorts[key]["completed"] += 1
    out = []
    for segment, stats in cohorts.items():
        starts = stats["starts"]
        comp = stats["completed"]
        out.append({
            "segment": segment,
            "starts": starts,
            "completion": round(comp / starts * 100, 1) if starts else None,
            "csat": None,
        })
    return out


async def sample_journey_paths(*, limit: int = 5) -> list[dict]:
    """Sample completed journeys with stitched paths for mining panel."""
    samples = []
    async for j in db.cj_journeys.find({"outcome": "completed"}, {"_id": 0, "journey_id": 1, "district": 1, "service_type": 1}).limit(limit * 3):
        path = await get_journey_path(j["journey_id"])
        if not path:
            continue
        samples.append({
            "journey_id": j["journey_id"],
            "district": j.get("district"),
            "service_type": j.get("service_type"),
            "stage_count": path.get("stage_count"),
            "stages_reached": path.get("stages_reached"),
            "event_count": len(path.get("events") or []),
        })
        if len(samples) >= limit:
            break
    return samples


def stage_slug(stage: str) -> str:
    return (
        stage.lower()
        .replace(" / ", "-")
        .replace("/", "-")
        .replace(" ", "-")
    )


def stage_from_slug(slug: str) -> str | None:
    for st in JOURNEY_STAGES:
        if stage_slug(st) == slug:
            return st
    return None


# KPIs most relevant per stage for drill-down links
STAGE_RELATED_KPIS: dict[str, list[str]] = {
    "Information Discovery": ["CJ-KPI-015", "CJ-KPI-016", "CJ-KPI-001"],
    "Service Selection": ["CJ-KPI-001", "CJ-KPI-004"],
    "Preparation": ["CJ-KPI-014", "CJ-KPI-020"],
    "Authentication": ["CJ-KPI-021", "CJ-KPI-022"],
    "Application / Forms": ["CJ-KPI-018", "CJ-KPI-019", "CJ-KPI-013", "CJ-KPI-020"],
    "Payment": ["CJ-KPI-023", "CJ-KPI-024", "CJ-KPI-025", "CJ-KPI-027"],
    "Appointment": ["CJ-KPI-028", "CJ-KPI-030", "CJ-KPI-031", "CJ-KPI-032", "CJ-KPI-033"],
    "Office Visit": ["CJ-KPI-034", "CJ-KPI-035", "CJ-KPI-036", "CJ-KPI-010"],
    "Registration Completion": ["CJ-KPI-002", "CJ-KPI-006"],
    "Search / Download": ["CJ-KPI-015", "CJ-KPI-008"],
    "Support / Grievance": ["CJ-KPI-037", "CJ-KPI-042", "CJ-KPI-040"],
    "Resolution / Feedback": ["CJ-KPI-047", "CJ-KPI-048", "CJ-KPI-057"],
}


async def _stage_error_counts(params: dict | None) -> dict[str, int]:
    ematch = _match_filter(params)
    counts: dict[str, int] = {}
    async for row in db.cj_journey_events.aggregate([
        {"$match": {**ematch, "status": {"$in": ["fail", "abandoned", "cancelled", "no_show"]}}},
        {"$group": {"_id": "$journey_stage", "n": {"$sum": 1}}},
    ]):
        if row["_id"]:
            counts[row["_id"]] = row["n"]
    return counts


async def _stage_grievance_counts(params: dict | None) -> dict[str, int]:
    ematch = _match_filter(params)
    counts: dict[str, int] = {}
    async for row in db.cj_journey_events.aggregate([
        {"$match": {**ematch, "event_name": {"$in": ["grievance_created", "support_contact_started"]}}},
        {"$group": {"_id": "$journey_stage", "n": {"$sum": 1}}},
    ]):
        if row["_id"]:
            counts[row["_id"]] = row["n"]
    return counts


async def _stage_dwell_hours(params: dict | None) -> dict[str, list[float]]:
    ematch = _match_filter(params)
    buckets: dict[str, list[float]] = {s: [] for s in JOURNEY_STAGES}
    async for row in db.cj_journey_events.aggregate([
        {"$match": {**ematch, "journey_stage": {"$in": JOURNEY_STAGES}}},
        {"$group": {
            "_id": {"journey_id": "$journey_id", "stage": "$journey_stage"},
            "tmin": {"$min": "$timestamp"},
            "tmax": {"$max": "$timestamp"},
        }},
    ]):
        stage = row["_id"]["stage"]
        try:
            t0 = datetime.fromisoformat(str(row["tmin"]).replace("Z", "+00:00"))
            t1 = datetime.fromisoformat(str(row["tmax"]).replace("Z", "+00:00"))
            hours = max(0.0, (t1 - t0).total_seconds() / 3600)
            if stage in buckets:
                buckets[stage].append(round(hours, 2))
        except (TypeError, ValueError):
            continue
    return buckets


def _pctile(vals: list[float], p: float) -> float | None:
    if not vals:
        return None
    from cj_metric_calc import percentile
    return percentile(vals, p)


async def compute_stage_drill(params: dict | None = None) -> list[dict]:
    """Per-stage conversion, duration percentiles, errors, and drill routes."""
    rollup = await compute_rollups(params)
    funnel = rollup.get("funnel_12") or []
    errors = await _stage_error_counts(params)
    grievances = await _stage_grievance_counts(params)
    dwell = await _stage_dwell_hours(params)
    rows = []
    for i, row in enumerate(funnel):
        stage = row["stage"]
        entrants = row.get("count") or 0
        nxt = funnel[i + 1].get("count") if i + 1 < len(funnel) else None
        conv = round(nxt / entrants * 100, 1) if nxt is not None and entrants else None
        drop = round(100 - conv, 1) if conv is not None else None
        durs = dwell.get(stage) or []
        rows.append({
            "stage": stage,
            "slug": stage_slug(stage),
            "entrants": entrants,
            "next_stage_entrants": nxt,
            "conversion_rate": conv,
            "drop_off_rate": drop,
            "errors": errors.get(stage, 0),
            "grievances": grievances.get(stage, 0),
            "duration_p50_hours": _pctile(durs, 50),
            "duration_p75_hours": _pctile(durs, 75),
            "duration_p90_hours": _pctile(durs, 90),
            "related_kpis": STAGE_RELATED_KPIS.get(stage, []),
            "drill_route": f"/citizen-journey/stage/{stage_slug(stage)}",
        })
    return rows


async def get_stage_drill_detail(stage: str, params: dict | None = None) -> dict | None:
    if stage not in JOURNEY_STAGES:
        return None
    rows = await compute_stage_drill(params)
    detail = next((r for r in rows if r["stage"] == stage), None)
    if not detail:
        return None
    ematch = {**_match_filter(params), "journey_stage": stage}
    events_by_name: dict[str, int] = {}
    async for row in db.cj_journey_events.aggregate([
        {"$match": ematch},
        {"$group": {"_id": "$event_name", "n": {"$sum": 1}}},
        {"$sort": {"n": -1}},
    ]):
        if row["_id"]:
            events_by_name[row["_id"]] = row["n"]
    return {
        **detail,
        "events_by_name": [{"event": k, "count": v} for k, v in events_by_name.items()],
        "integration_status": "event_mart",
    }


async def build_digital_experience(params: dict | None = None) -> dict:
    rollup = await compute_rollups(params)
    return {
        "module_id": "M4",
        "integration_status": "event_mart" if rollup.get("journey_count") else "pending_mart",
        "kpis": [
            "CJ-KPI-008", "CJ-KPI-015", "CJ-KPI-016", "CJ-KPI-017",
            "CJ-KPI-018", "CJ-KPI-019", "CJ-KPI-020", "CJ-KPI-021", "CJ-KPI-022",
            "CJ-KPI-013", "CJ-KPI-014",
        ],
        "search": {
            "submitted": rollup.get("search_total") or 0,
            "success": rollup.get("search_success") or 0,
            "zero_result": max(0, (rollup.get("search_total") or 0) - (rollup.get("search_success") or 0)),
        },
        "forms": {
            "starts": rollup.get("form_starts") or 0,
            "submitted": rollup.get("form_done") or 0,
            "errors": rollup.get("form_errors") or 0,
            "saved": rollup.get("form_saved") or 0,
            "corrected": rollup.get("form_corrected") or 0,
            "resubmitted": rollup.get("form_resubmitted") or 0,
        },
        "auth": {
            "attempts": rollup.get("auth_attempts") or 0,
            "succeeded": rollup.get("auth_ok") or 0,
            "otp_failed": rollup.get("otp_fail") or 0,
        },
        "stages": ["Authentication", "Application / Forms", "Information Discovery"],
    }


async def build_payment_experience(params: dict | None = None) -> dict:
    rollup = await compute_rollups(params)
    started = rollup.get("pay_started") or 0
    ok = rollup.get("pay_ok") or 0
    fail = rollup.get("pay_fail") or 0
    retries = max(0, started - ok)
    recon = rollup.get("reconciliation_hours") or []
    return {
        "module_id": "M5",
        "integration_status": "event_mart" if rollup.get("journey_count") else "pending_mart",
        "kpis": ["CJ-KPI-023", "CJ-KPI-024", "CJ-KPI-025", "CJ-KPI-026", "CJ-KPI-027"],
        "waterfall": [
            {"step": "Payment started", "value": started, "kind": "total"},
            {"step": "Succeeded", "value": ok, "kind": "add"},
            {"step": "Failed", "value": fail, "kind": "sub"},
            {"step": "Retries", "value": retries, "kind": "sub"},
        ],
        "methods": [],
        "reconciliation": {
            "p50_hours": _pctile(recon, 50),
            "p75_hours": _pctile(recon, 75),
            "p90_hours": _pctile(recon, 90),
            "count": len(recon),
        },
        "abandon_after_fail": rollup.get("pay_fail_abandon") or 0,
    }


async def build_appointment_experience(params: dict | None = None) -> dict:
    rollup = await compute_rollups(params)
    wait = rollup.get("office_wait_minutes") or []
    service = rollup.get("office_service_minutes") or []
    lead = rollup.get("appt_lead_days") or []
    office_j = rollup.get("office_journeys") or 0
    return {
        "module_id": "M6",
        "integration_status": "event_mart" if rollup.get("journey_count") else "pending_mart",
        "kpis": [
            "CJ-KPI-028", "CJ-KPI-029", "CJ-KPI-030", "CJ-KPI-031", "CJ-KPI-032", "CJ-KPI-033",
            "CJ-KPI-034", "CJ-KPI-035", "CJ-KPI-036", "CJ-KPI-010",
        ],
        "appointment": {
            "searches": rollup.get("appt_search") or 0,
            "booked": rollup.get("appt_booked") or 0,
            "rescheduled": rollup.get("appt_resched") or 0,
            "cancelled": rollup.get("appt_cancel") or 0,
            "no_show": rollup.get("appt_noshow") or 0,
            "lead_p50_days": _pctile(lead, 50),
            "lead_p90_days": _pctile(lead, 90),
        },
        "office": {
            "check_ins": rollup.get("office_checkins") or 0,
            "completed": rollup.get("office_completed") or 0,
            "journeys": office_j,
            "wait_p50_min": _pctile(wait, 50),
            "wait_p90_min": _pctile(wait, 90),
            "service_p50_min": _pctile(service, 50),
            "service_p90_min": _pctile(service, 90),
            "ftr_rate": round((rollup.get("office_ftr") or 0) / office_j * 100, 1) if office_j else None,
            "repeat_visit_rate": round((rollup.get("repeat_visits") or 0) / office_j * 100, 1) if office_j else None,
        },
        "office_link": "/office",
    }


async def build_support_experience(params: dict | None = None) -> dict:
    rollup = await compute_rollups(params)
    journey = await db.citizen_journey.find_one({"id": "statewide"}, {"_id": 0, "call_drivers": 1}) or {}
    handle = rollup.get("support_handle_minutes") or []
    drivers = journey.get("call_drivers") or []
    mart_drivers: list[dict] = []
    for theme, count in sorted((rollup.get("grievance_themes") or {}).items(), key=lambda x: -x[1])[:5]:
        mart_drivers.append({"driver": theme, "calls": count, "avoidable": round(count * 0.35, 0)})
    return {
        "module_id": "M7",
        "integration_status": "event_mart" if rollup.get("journey_count") else "pending_mart",
        "kpis": ["CJ-KPI-037", "CJ-KPI-038", "CJ-KPI-039", "CJ-KPI-040", "CJ-KPI-041", "CJ-KPI-011"],
        "support": {
            "started": rollup.get("support_started") or 0,
            "resolved": rollup.get("support_resolved") or 0,
            "repeat_contacts": rollup.get("support_repeat") or 0,
            "aht_p50_min": _pctile(handle, 50),
            "aht_p90_min": _pctile(handle, 90),
            "avoidable_pct": round((rollup.get("support_avoidable") or 0) / max(rollup.get("support_classified") or 0, 1) * 100, 1),
        },
        "call_drivers": drivers or mart_drivers,
    }


async def build_grievance_experience(params: dict | None = None) -> dict:
    rollup = await compute_rollups(params)
    themes = rollup.get("grievance_themes") or {}
    theme_rows = [{"theme": k, "count": v} for k, v in sorted(themes.items(), key=lambda x: -x[1])]
    if not theme_rows:
        theme_rows = [
            {"theme": "Appointment slots", "count": 0},
            {"theme": "Document rejection", "count": 0},
            {"theme": "Payment failure", "count": 0},
        ]
    lifecycle = [
        {"stage": "Created", "count": rollup.get("griev_created") or 0},
        {"stage": "Resolved", "count": rollup.get("griev_resolved") or 0},
        {"stage": "Open", "count": max(0, (rollup.get("griev_created") or 0) - (rollup.get("griev_resolved") or 0))},
    ]
    res_h = rollup.get("grievance_resolution_hours") or []
    return {
        "module_id": "M8",
        "integration_status": "event_mart" if rollup.get("journey_count") else "pending_mart",
        "kpis": ["CJ-KPI-042", "CJ-KPI-043", "CJ-KPI-044", "CJ-KPI-045", "CJ-KPI-046"],
        "themes": theme_rows,
        "lifecycle": lifecycle,
        "resolution": {
            "p50_hours": _pctile(res_h, 50),
            "p90_hours": _pctile(res_h, 90),
            "severity_avg": round(sum(rollup.get("grievance_severity") or []) / max(len(rollup.get("grievance_severity") or []), 1), 1) if rollup.get("grievance_severity") else None,
        },
    }


async def build_satisfaction_experience(params: dict | None = None) -> dict:
    rollup = await compute_rollups(params)
    journey = await db.citizen_journey.find_one({"id": "statewide"}, {"_id": 0, "csat_trend": 1}) or {}
    csat_scores = rollup.get("csat_scores") or []
    effort_scores = rollup.get("effort_scores") or []
    distribution = {"1": 0, "2": 0, "3": 0, "4": 0, "5": 0}
    for s in csat_scores:
        k = str(int(min(5, max(1, round(s)))))
        distribution[k] = distribution.get(k, 0) + 1
    return {
        "module_id": "M9",
        "integration_status": "event_mart" if csat_scores else ("seed_mart" if journey.get("csat_trend") else "pending_mart"),
        "kpis": ["CJ-KPI-047", "CJ-KPI-048", "CJ-KPI-009", "CJ-KPI-057"],
        "csat_trend": journey.get("csat_trend") or [],
        "csat_distribution": [{"rating": k, "count": v} for k, v in distribution.items() if v],
        "effort_scores": effort_scores,
        "response_count": len(csat_scores),
    }


async def build_language_experience(params: dict | None = None) -> dict:
    rollup = await compute_rollups(params)
    journey = await db.citizen_journey.find_one({"id": "statewide"}, {"_id": 0, "languages": 1}) or {}
    lang_counts = rollup.get("lang_counts") or {}
    total = sum(lang_counts.values()) or 0
    share_rows = []
    if lang_counts:
        share_rows = [{"lang": lang, "share": round(n / total * 100, 1)} for lang, n in sorted(lang_counts.items(), key=lambda x: -x[1])]
    else:
        share_rows = journey.get("languages") or []
    switch_by_lang: dict[str, int] = {}
    ematch = _match_filter(params)
    async for row in db.cj_journey_events.aggregate([
        {"$match": {**ematch, "event_name": "language_switched"}},
        {"$group": {"_id": "$to_lang", "n": {"$sum": 1}}},
    ]):
        if row["_id"]:
            switch_by_lang[row["_id"]] = row["n"]
    return {
        "module_id": "M10",
        "integration_status": "event_mart" if rollup.get("journey_count") else "pending_mart",
        "kpis": ["CJ-KPI-049", "CJ-KPI-050"],
        "language_share": share_rows,
        "switches": rollup.get("language_switches") or 0,
        "multilingual_sessions": rollup.get("multilingual_sessions") or 0,
        "switch_by_language": [{"lang": k, "count": v} for k, v in sorted(switch_by_lang.items(), key=lambda x: -x[1])],
    }


def _compress_stages(stages: list[str]) -> list[str]:
    out: list[str] = []
    for stage in stages:
        if not out or out[-1] != stage:
            out.append(stage)
    return out


async def compute_top_journey_paths(params: dict | None = None, *, limit: int = 8) -> list[dict]:
    """Frequent stage-path signatures from mart journeys."""
    jmatch = _match_filter(params)
    path_counts: dict[str, int] = {}
    async for j in db.cj_journeys.find(jmatch, {"journey_id": 1}).limit(800):
        events = await db.cj_journey_events.find(
            {"journey_id": j["journey_id"], "journey_stage": {"$in": JOURNEY_STAGES}},
            {"journey_stage": 1, "timestamp": 1},
        ).sort("timestamp", 1).to_list(120)
        stages = _compress_stages([e["journey_stage"] for e in events if e.get("journey_stage")])
        if len(stages) < 4:
            continue
        sig = " → ".join(stages[:6])
        path_counts[sig] = path_counts.get(sig, 0) + 1
    return sorted(
        [{"path": path, "journeys": count} for path, count in path_counts.items()],
        key=lambda row: -row["journeys"],
    )[:limit]


async def compute_cohort_dimensions(params: dict | None = None) -> list[dict]:
    """Cohort completion by device, channel, and language."""
    jmatch = _match_filter(params)
    rows: list[dict] = []
    for dim in ("device", "channel", "language"):
        async for row in db.cj_journeys.aggregate([
            {"$match": jmatch},
            {"$group": {
                "_id": f"${dim}",
                "starts": {"$sum": 1},
                "completed": {"$sum": {"$cond": [{"$eq": ["$outcome", "completed"]}, 1, 0]}},
            }},
            {"$sort": {"starts": -1}},
        ]):
            segment = row["_id"]
            if not segment:
                continue
            starts = row["starts"] or 0
            completed = row["completed"] or 0
            rows.append({
                "segment": segment,
                "dimension": dim,
                "starts": starts,
                "completion": round(completed / starts * 100, 1) if starts else None,
                "csat": None,
            })
    return rows


async def compute_incident_signals(params: dict | None = None) -> list[dict]:
    """Stage-level error signals for incident correlation."""
    ematch = _match_filter(params)
    rows: list[dict] = []
    async for row in db.cj_journey_events.aggregate([
        {"$match": {**ematch, "event_name": {"$in": ["technical_error", "payment_failed", "otp_failed", "form_field_error"]}}},
        {"$group": {"_id": {"stage": "$journey_stage", "event": "$event_name"}, "n": {"$sum": 1}}},
        {"$sort": {"n": -1}},
        {"$limit": 12},
    ]):
        stage = row["_id"].get("stage") or "Unknown"
        rows.append({
            "stage": stage,
            "signal": row["_id"].get("event"),
            "count": row["n"],
        })
    return rows


async def compute_latency_breakdown(params: dict | None = None) -> list[dict]:
    """Latency percentiles by API surface from technical_error events."""
    ematch = _match_filter(params)
    by_api: dict[str, list[float]] = {}
    async for ev in db.cj_journey_events.find(
        {**ematch, "event_name": "technical_error", "latency_ms": {"$exists": True}},
        {"api": 1, "latency_ms": 1},
    ):
        api = ev.get("api") or "unknown"
        if ev.get("latency_ms") is not None:
            by_api.setdefault(api, []).append(float(ev["latency_ms"]))
    rows = []
    for api, vals in sorted(by_api.items(), key=lambda x: -len(x[1])):
        rows.append({
            "api": api,
            "count": len(vals),
            "p50_ms": _pctile(vals, 50),
            "p90_ms": _pctile(vals, 90),
        })
    return rows


def _opportunity_score(item: dict) -> float:
    return round(
        (item["impact"] * item["severity"] * item["frequency"] * item["strategic"])
        / max(item["effort"], 1)
        / 10000,
        1,
    )


def build_improvement_backlog(rollup: dict) -> list[dict]:
    """Governed improvement backlog with opportunity scores (M13)."""
    items: list[dict] = []
    themes = rollup.get("grievance_themes") or {}
    for theme, count in sorted(themes.items(), key=lambda x: -x[1])[:5]:
        items.append({
            "id": f"imp-{theme.lower().replace(' ', '-').replace('/', '-')[:24]}",
            "title": f"Reduce {theme.lower()} friction",
            "module": "M8",
            "impact": min(95, 40 + count * 3),
            "severity": 72,
            "frequency": min(90, count * 2 + 20),
            "strategic": 78,
            "effort": 48,
            "status": "prioritised",
        })
    if rollup.get("pay_fail"):
        items.append({
            "id": "imp-payment-retry",
            "title": "Payment retry guidance",
            "module": "M5",
            "impact": 88,
            "severity": 75,
            "frequency": min(90, (rollup.get("pay_fail") or 0) // 5 + 30),
            "strategic": 82,
            "effort": 35,
            "status": "in_progress",
        })
    if rollup.get("support_avoidable"):
        items.append({
            "id": "imp-avoidable-calls",
            "title": "Deflect avoidable support contacts",
            "module": "M7",
            "impact": 80,
            "severity": 68,
            "frequency": min(85, (rollup.get("support_avoidable") or 0) // 3 + 25),
            "strategic": 70,
            "effort": 42,
            "status": "planned",
        })
    if not items:
        items = [
            {"id": "imp-sms-reminder", "title": "SMS appointment reminder", "module": "M6",
             "impact": 75, "severity": 60, "frequency": 55, "strategic": 70, "effort": 30, "status": "running"},
            {"id": "imp-marathi-help", "title": "Marathi contextual help", "module": "M10",
             "impact": 68, "severity": 55, "frequency": 50, "strategic": 65, "effort": 28, "status": "completed"},
        ]
    for item in items:
        item["opportunity_score"] = _opportunity_score(item)
    return sorted(items, key=lambda row: -row["opportunity_score"])


async def build_mining_experience(params: dict | None = None) -> dict:
    rollup = await compute_rollups(params)
    funnel = rollup.get("funnel_12") or []
    sankey_links = []
    for i in range(len(funnel) - 1):
        sankey_links.append({
            "source": funnel[i]["stage"],
            "target": funnel[i + 1]["stage"],
            "value": funnel[i + 1].get("count") or 0,
        })
    cohorts = await compute_cohort_summary(params)
    dimensions = await compute_cohort_dimensions(params)
    paths = await compute_top_journey_paths(params)
    samples = await sample_journey_paths(limit=5)
    return {
        "module_id": "M11",
        "integration_status": "event_mart" if rollup.get("journey_count") else "pending_mart",
        "kpis": ["CJ-KPI-001", "CJ-KPI-002", "CJ-KPI-006", "CJ-KPI-007"],
        "funnel": funnel,
        "sankey": {"nodes": [f["stage"] for f in funnel], "links": sankey_links},
        "cohorts": cohorts,
        "cohort_dimensions": dimensions,
        "top_paths": paths,
        "sample_paths": samples,
    }


async def build_incidents_experience(params: dict | None = None) -> dict:
    rollup = await compute_rollups(params)
    incidents = await db.incidents.find({}, {"_id": 0}).to_list(20)
    if not incidents:
        incidents = [
            {"id": "INC-1", "title": "e-ASR latency spike", "severity": "Medium", "mttr_min": 40, "system": "e-ASR"},
            {"id": "INC-2", "title": "Payment gateway timeout", "severity": "High", "mttr_min": 25, "system": "GRAS"},
        ]
    signals = await compute_incident_signals(params)
    latency = await compute_latency_breakdown(params)
    impact_chain = []
    for inc in incidents[:6]:
        affected = max(1, (rollup.get("journeys_with_tech_error") or 0) // max(len(incidents), 1))
        impact_chain.append({
            "incident_id": inc.get("id"),
            "title": inc.get("title"),
            "severity": inc.get("severity"),
            "mttr_min": inc.get("mttr_min"),
            "affected_journeys": affected,
            "citizen_stage": signals[0]["stage"] if signals else "Application / Forms",
        })
    lat = rollup.get("latency_ms") or []
    return {
        "module_id": "M12",
        "integration_status": "event_mart" if rollup.get("journey_count") else "pending_mart",
        "kpis": ["CJ-KPI-051", "CJ-KPI-052", "CJ-KPI-053", "CJ-KPI-054"],
        "incidents": incidents,
        "impact_chain": impact_chain,
        "error_signals": signals,
        "latency_breakdown": latency,
        "latency": {
            "p50_ms": _pctile(lat, 50),
            "p75_ms": _pctile(lat, 75),
            "p90_ms": _pctile(lat, 90),
            "count": len(lat),
        },
        "tech_errors": rollup.get("tech_errors") or 0,
        "journeys_with_tech_error": rollup.get("journeys_with_tech_error") or 0,
    }


async def build_improvement_experience(params: dict | None = None) -> dict:
    rollup = await compute_rollups(params)
    backlog = build_improvement_backlog(rollup)
    experiments = [
        {
            "id": f"exp-{item['id']}",
            "name": item["title"],
            "lift_pct": round(item["opportunity_score"] / 8, 1),
            "status": item["status"],
            "module": item["module"],
        }
        for item in backlog[:5]
    ]
    matrix = [
        {
            "name": item["title"],
            "impact": item["impact"],
            "effort": item["effort"],
            "opportunity_score": item["opportunity_score"],
            "status": item["status"],
        }
        for item in backlog
    ]
    top_score = backlog[0]["opportunity_score"] if backlog else None
    return {
        "module_id": "M13",
        "integration_status": "event_mart" if rollup.get("journey_count") else "pending_mart",
        "kpis": ["CJ-KPI-056"],
        "backlog": backlog,
        "experiments": experiments,
        "impact_effort_matrix": matrix,
        "top_opportunity_score": top_score,
    }


async def compute_event_coverage_detail(params: dict | None = None) -> list[dict]:
    """Per-event instrumentation status for the CJ event catalogue."""
    ematch = _match_filter(params)
    names_present = set(await db.cj_journey_events.distinct("event_name", ematch))
    rows = []
    for ev in EVENT_CATALOGUE:
        rows.append({
            "event": ev["name"],
            "stage": ev["stage"],
            "required": bool(ev.get("required")),
            "present": ev["name"] in names_present,
        })
    return rows


async def compute_dq_stage_matrix(params: dict | None = None) -> list[dict]:
    """Stage-level event volume and journey linking quality."""
    ematch = _match_filter(params)
    rows: list[dict] = []
    for stage in JOURNEY_STAGES:
        stage_events = await db.cj_journey_events.count_documents({**ematch, "journey_stage": stage})
        linked = await db.cj_journey_events.count_documents({
            **ematch,
            "journey_stage": stage,
            "journey_id": {"$exists": True, "$ne": ""},
        })
        rows.append({
            "stage": stage,
            "events": stage_events,
            "linking_pct": round(linked / max(stage_events, 1) * 100, 1),
            "row": stage,
            "col": "Linking %",
            "value": round(linked / max(stage_events, 1) * 100, 1),
        })
    return rows


async def build_data_quality_experience(params: dict | None = None) -> dict:
    rollup = await compute_rollups(params)
    dq = rollup.get("dq") or {}
    coverage = await compute_event_coverage_detail(params)
    stage_matrix = await compute_dq_stage_matrix(params)
    missing = [{"event": name, "stage": EVENT_TO_STAGE.get(name, "Unknown")} for name in dq.get("missing_required_events") or []]
    return {
        "module_id": "M14",
        "integration_status": "event_mart" if rollup.get("journey_count") else "pending_mart",
        "kpis": ["CJ-KPI-058", "CJ-KPI-059", "CJ-KPI-060", "CJ-KPI-061", "CJ-KPI-062"],
        "dq": dq,
        "catalogue_size": len(EVENT_CATALOGUE),
        "event_coverage": coverage,
        "missing_required": missing,
        "stage_linking": stage_matrix,
        "journey_count": rollup.get("journey_count") or 0,
        "event_total": rollup.get("event_total") or 0,
    }


async def build_governance_experience(params: dict | None = None) -> dict:
    from cj_metric_calc import evaluate_from_mart
    from cj_metric_registry import CJ_METRIC_VERSION, CJ_MODULES, cj_known_ids, list_cj_metrics

    rollup = await compute_rollups(params)
    all_kpis = list_cj_metrics()
    family_counts: dict[str, int] = {}
    module_counts: dict[str, int] = {}
    integration_rows: list[dict] = []
    mart_integrated = 0
    for rec in all_kpis:
        family_counts[rec["family"]] = family_counts.get(rec["family"], 0) + 1
        module_counts[rec["module_id"]] = module_counts.get(rec["module_id"], 0) + 1
        status = "pending_mart"
        if rollup.get("journey_count"):
            ev = evaluate_from_mart(rec["id"], rollup)
            status = ev.get("integration_status", "pending_mart")
            if status == "event_mart":
                mart_integrated += 1
        integration_rows.append({
            "id": rec["id"],
            "name": rec["name"],
            "module_id": rec["module_id"],
            "family": rec["family"],
            "integration_status": status,
            "drill_route": f"/citizen-journey/kpi/{rec['id']}",
        })

    return {
        "module_id": "M15",
        "integration_status": "event_mart" if rollup.get("journey_count") else "pending_mart",
        "kpis": [],
        "version": CJ_METRIC_VERSION,
        "kpi_count": len(all_kpis),
        "mart_integrated": mart_integrated,
        "pending_kpis": len(all_kpis) - mart_integrated,
        "families": [{"family": k, "count": v} for k, v in sorted(family_counts.items(), key=lambda x: -x[1])],
        "modules": [
            {"module_id": mid, "name": CJ_MODULES[mid], "kpi_count": module_counts.get(mid, 0)}
            for mid in sorted(CJ_MODULES)
        ],
        "integration_matrix": integration_rows,
        "registry_route": "/citizen-journey/registry",
        "catalogue_ids": len(cj_known_ids()),
    }


async def build_citizen_command_overview(params: dict | None = None) -> dict:
    """M1 executive command payload — fully mart-backed (Phase 8)."""
    from cj_metric_calc import evaluate_kpi

    rollup = await compute_rollups(params)
    doc = await db.citizen_journey.find_one({"id": "statewide"}, {"_id": 0}) or {}
    funnel = rollup.get("funnel_12") or doc.get("funnel_12") or doc.get("funnel") or []
    starts = rollup.get("starts") or (funnel[0]["count"] if funnel else 0)
    completed = rollup.get("completed") or (funnel[-1]["count"] if funnel else 0)
    durations = rollup.get("durations_hours") or []
    avg_days = round(sum(durations) / len(durations) / 24, 1) if durations else None

    k002 = evaluate_kpi("CJ-KPI-002", journey=doc, rollup=rollup)
    k003 = evaluate_kpi("CJ-KPI-003", journey=doc, rollup=rollup)
    k006 = evaluate_kpi("CJ-KPI-006", journey=doc, rollup=rollup)
    k008 = evaluate_kpi("CJ-KPI-008", journey=doc, rollup=rollup)
    k009 = evaluate_kpi("CJ-KPI-009", journey=doc, rollup=rollup)
    k047 = evaluate_kpi("CJ-KPI-047", journey=doc, rollup=rollup)
    k055 = evaluate_kpi("CJ-KPI-055", journey=doc, rollup=rollup)
    k057 = evaluate_kpi("CJ-KPI-057", journey=doc, rollup=rollup)

    csat_scores = rollup.get("csat_scores") or []
    csat_mean = round(sum(csat_scores) / len(csat_scores), 1) if csat_scores else None
    if csat_mean is None and doc.get("csat_trend"):
        vals = [float(r["csat"]) for r in doc["csat_trend"] if r.get("csat") is not None]
        csat_mean = round(sum(vals) / len(vals), 1) if vals else None

    lang_counts = rollup.get("lang_counts") or {}
    total_lang = sum(lang_counts.values()) or 0
    languages = (
        [{"lang": lang, "share": round(n / total_lang * 100, 1)} for lang, n in sorted(lang_counts.items(), key=lambda x: -x[1])]
        if total_lang
        else (doc.get("languages") or [])
    )

    frictions_stage = await compute_friction_matrix(params)
    if not frictions_stage:
        frictions_stage = doc.get("frictions") or []
    frictions_district = await compute_friction_by_district(params)
    districts = await compute_district_rollups(params)
    cohorts = await compute_cohort_summary(params)
    hotspots = await compute_complaint_hotspots(params)
    if not hotspots:
        hotspots = doc.get("hotspots") or []
    backlog = build_improvement_backlog(rollup)[:3]
    cei_trend = compute_cei_trend(doc.get("csat_trend") or [], rollup)

    call_drivers = doc.get("call_drivers") or []
    themes = rollup.get("grievance_themes") or {}
    if themes and not call_drivers:
        call_drivers = [
            {"driver": theme, "calls": count, "avoidable": round(count * 0.35, 0)}
            for theme, count in sorted(themes.items(), key=lambda x: -x[1])[:6]
        ]

    alerts: list[dict] = []
    if k003.get("value") is not None and k003["value"] > 18:
        alerts.append({"severity": "warning", "message": f"Abandonment rate {k003['value']}% above target", "module": "M1"})
    if k055.get("value") is not None and k055["value"] > 25:
        alerts.append({"severity": "warning", "message": f"Friction score {k055['value']} elevated", "module": "M3"})
    for item in backlog[:2]:
        alerts.append({"severity": "info", "message": item["title"], "module": item.get("module", "M13")})

    experiments = [
        {
            "id": f"exp-{item['id']}",
            "name": item["title"],
            "lift_pct": round(item["opportunity_score"] / 8, 1),
            "status": item["status"],
        }
        for item in build_improvement_backlog(rollup)[:5]
    ]

    def _pct(a: float, b: float) -> float:
        return round(a / b * 100, 1) if b else 0.0

    return {
        "kpis": {
            "journey_starts": starts,
            "completion_rate": k002.get("value") if k002.get("value") is not None else _pct(completed, starts),
            "abandonment_rate": k003.get("value") if k003.get("value") is not None else round(100 - _pct(completed, starts), 1),
            "first_time_right": k006.get("value") if k006.get("value") is not None else None,
            "avg_journey_days": avg_days,
            "digital_completion": k008.get("value"),
            "effort_index": k009.get("value"),
            "csat": csat_mean,
            "experience_index": k057.get("value"),
            "friction_score": k055.get("value"),
        },
        "funnel": funnel,
        "funnel_stages": len(funnel),
        "mart_version": doc.get("mart_version") or ("cj-event-v1" if rollup.get("journey_count") else None),
        "integration_status": "event_mart" if rollup.get("journey_count") else "seed_mart",
        "frictions": frictions_stage,
        "frictions_stage": frictions_stage,
        "frictions_district": frictions_district,
        "friction_stage_order": JOURNEY_STAGES,
        "csat_trend": doc.get("csat_trend") or [],
        "cei_trend": cei_trend,
        "call_drivers": call_drivers,
        "languages": languages,
        "cohorts": cohorts,
        "hotspots": hotspots,
        "district_map": districts,
        "alerts": alerts,
        "backlog": backlog,
        "experiments": experiments,
    }

