## Phase 9 — Hardening: formulas, E2E, RBAC, a11y (2026-08-24)

**Status: COMPLETE (hardening exit gate)**

| Deliverable | Path |
|-------------|------|
| All 62 KPI formula tests | `backend/test_cj_all_kpis_formula.py` — parametrized `FULL_ROLLUP` |
| CJ geo RBAC clamp | `backend/cj_query.py` → `enforce_cj_scope()` wired in `cj_metric_service.py` |
| RBAC unit tests | `backend/test_cj_rbac_scope.py` |
| Live JWT CJ smoke | `backend/scripts/test_cj_rbac_smoke.py` |
| Playwright citizen journey paths | `frontend/e2e/09-citizen-journey.spec.js` |
| Playwright CJ RBAC | `frontend/e2e/10-cj-rbac.spec.js` |
| A11y smoke needles | `frontend/scripts/a11y-smoke.js` — Citizen + CJ registry/KPI/experience |

**Exit gate:** All 62 CJ-KPIs return `event_mart` values from a comprehensive rollup fixture; CJ summary/experience APIs enforce division/district scope; E2E covers command centre → registry → KPI drill → experience; a11y contract includes CJ routes.

**Next:** Production integration adapters (CRM, CDR, payment gateway telemetry) per external blockers table.

---

## Phase 8 — M1 executive command & P1 gap closure (2026-08-24)

**Status: COMPLETE (command centre exit gate)**

| Deliverable | Path |
|-------------|------|
| Mart-backed citizen overview | `GET /api/citizen/overview` via `build_citizen_command_overview()` |
| CEI + friction KPIs on command strip | `CJ-KPI-057`, `CJ-KPI-055` cards on `/citizen` |
| CEI trend + district completion map | `cei_trend`, `district_map` panels |
| Clickable friction heatmap | Stage drill + district filter; stage/district matrix switcher |
| Command alerts + improvement backlog | `alerts`, `backlog` from mart |
| Wave grievances/experiments | Mart themes + improvement backlog (replaces hardcoded mocks) |
| Tests | `test_citizen_command_overview.py` |

**Exit gate:** M1 executive command centre is mart-backed end-to-end with no hardcoded KPI fallbacks; friction heatmap is interactive; CEI trend and district map are live.

**Next:** ~~Phase 9~~ → production integration adapters (external blockers).

---

## Phase 7 — M14–M15 data quality & governance (2026-08-24)

**Status: COMPLETE (governance exit gate)**

| Deliverable | Path |
|-------------|------|
| Data quality experience (M14) | `GET /api/citizen-journey/experiences/data-quality` → `/citizen-journey/data-quality` |
| Governance experience (M15) | `GET /api/citizen-journey/experiences/governance` → `/citizen-journey/governance` |
| Extended DQ rollups | `duplicate_event_pct`, `classification_confidence`, `missing_required_events` |
| KPI calc | `CJ-KPI-062` classification confidence |
| Tests | `test_m14_m15_kpis_from_rollup`, module route tests |

**Exit gate:** All 15 CJ modules have dedicated experiences or module dashboards; M14 surfaces event-mart DQ KPIs; M15 exposes full 62-KPI governance matrix with integration status.

**Next:** ~~Phase 8~~ → Phase 9 hardening (tests, E2E, RBAC).

---

## Phase 6 — M11–M13 mining, incidents & improvement (2026-08-24)

**Status: COMPLETE (analytics exit gate)**

| Deliverable | Path |
|-------------|------|
| Journey mining experience (M11) | `GET /api/citizen-journey/experiences/mining` → `/citizen-journey/mining` |
| Incident correlation (M12) | `GET /api/citizen-journey/experiences/incidents` → `/citizen-journey/incidents` |
| Improvement backlog (M13) | `GET /api/citizen-journey/experiences/improvement` → `/citizen-journey/improvement` |
| Extended KPI calc | `CJ-KPI-052`–`056` (fixed 051–055 semantics) |
| Mart rollups | `journeys_with_tech_error`, `tech_error_abandon`, `latency_ms` |
| Tests | `test_m11_m13_kpis_from_rollup` |

**Exit gate:** M11–M13 have dedicated experience pages with path mining, incident impact chains, and governed improvement backlog with opportunity scores.

**Next:** ~~Phase 7~~ → P1 gap closure and production hardening.

---

## Phase 5 — M7–M10 voice & experience modules (2026-08-24)

**Status: COMPLETE (voice/experience exit gate)**

| Deliverable | Path |
|-------------|------|
| Support experience (M7) | `GET /api/citizen-journey/experiences/support` → `/citizen-journey/support` |
| Grievance experience (M8) | `GET /api/citizen-journey/experiences/grievance` → `/citizen-journey/grievance` |
| Satisfaction experience (M9) | `GET /api/citizen-journey/experiences/satisfaction` → `/citizen-journey/satisfaction` |
| Language experience (M10) | `GET /api/citizen-journey/experiences/language` → `/citizen-journey/language` |
| Extended KPI calc | `CJ-KPI-039`, `043`–`046`, `050`; fixed `011`, `040` |
| Mart events | `language_switched`; support/grievance metadata on events |
| Tests | `test_m7_m10_kpis_from_rollup` |

**Exit gate:** M7–M10 have dedicated experience pages with mart-backed KPIs, themes, lifecycle, CSAT, and language analytics.

**Next:** ~~Phase 6~~ → Phase 7 data quality & governance modules.

---

## Phase 4 — M4–M6 experiences & stage drill (2026-08-24)

**Status: COMPLETE (experience exit gate)**

| Deliverable | Path |
|-------------|------|
| Per-stage drill API (12 stages) | `GET /api/citizen-journey/stages/drill`, `GET /api/citizen-journey/stages/{slug}/drill` |
| Digital experience (M4) | `GET /api/citizen-journey/experiences/digital` → `/citizen-journey/digital` |
| Payment experience (M5) | `GET /api/citizen-journey/experiences/payment` → `/citizen-journey/payment` |
| Appointment experience (M6) | `GET /api/citizen-journey/experiences/appointment` → `/citizen-journey/appointment` |
| Stage drill page | `frontend/src/pages/CitizenJourneyStage.js` |
| Experience page | `frontend/src/pages/CitizenJourneyExperience.js` |
| Extended M4–M6 KPI calc | `CJ-KPI-013`…`036`, `026`, `029`, `034`, `035` |
| Clickable funnel → stage drill | `Citizen.js`, `CitizenJourneyModule.js` |
| Tests | `backend/test_cj_journey_mart.py` (stage slug, M4–M6 KPIs) |

**Exit gate:** M4/M5/M6 have dedicated experience pages with mart-backed KPIs; all 12 stages have drill routes with conversion, duration percentiles, errors, and related KPI links.

**Next:** ~~Phase 5~~ → Phase 6 mining, incidents, improvement.

---

## Phase 3 — Module dashboards M1–M15 (2026-08-24)

**Status: COMPLETE (module dashboard exit gate)**

| Deliverable | Path |
|-------------|------|
| Module registry (15 modules) | `backend/cj_module_registry.py` |
| District / friction / cohort mart aggregations | `backend/cj_journey_mart.py` |
| Module dashboard API | `GET /api/citizen-journey/modules`, `GET /api/citizen-journey/modules/{id}/dashboard` |
| Reusable module page | `frontend/src/pages/CitizenJourneyModule.js` |
| Module hub on registry | `frontend/src/pages/CitizenJourneyRegistry.js` |
| M1 CEI on citizen home | `Citizen.js`, `analytics.py` |
| Tests | `backend/test_cj_module_registry.py` |

**Exit gate:** All 15 functional modules have dedicated routes with mart-backed KPI strips and module-specific panels (funnel, map, heatmap, breakdowns).

**Next:** ~~Phase 4~~ → Phase 5 M7–M10 modules.

---

## Phase 2 — Event mart & journey stitching (2026-08-24)

**Status: COMPLETE (mart exit gate)**

| Deliverable | Path |
|-------------|------|
| 12-stage model + event catalogue | `backend/cj_journey_mart.py` |
| Mart collections + seed (2,500 journeys) | `cj_journeys`, `cj_journey_events` |
| Journey stitching | `stitch_journey_path()`, `get_journey_path()` |
| Rollups for KPI evaluation | `compute_rollups()` |
| Mart-backed KPI calc | `evaluate_from_mart()` in `cj_metric_calc.py` |
| Service + API integration | `cj_metric_service.py`, `cj_metric_intel.py` |
| Startup seed | `ensure_cj_journey_mart()` in `server.py` / `seed.py` |
| Citizen overview mart KPIs | `analytics.py` `/citizen/overview` |
| Data model doc | `docs/citizen-journey-data-model.md` |
| Event dictionary doc | `docs/citizen-journey-event-dictionary.md` |
| Tests | `backend/test_cj_journey_mart.py` |

**New API routes**

- `GET /api/citizen-journey/stages`
- `GET /api/citizen-journey/events/catalogue`
- `GET /api/citizen-journey/journeys/{journey_id}/path`
- `GET /api/citizen-journey/data-quality`

**Exit gate:** Complete journey reconstructable across all 12 stages; ~40 KPIs compute from event mart; statewide funnel synced to 12 stages.

**Next:** ~~Phase 3~~ → Phase 4 dedicated digital/payment/appointment experiences.

---

## Phase 1 — Foundation & KPI semantic layer (2026-08-24)

**Status: COMPLETE (registry exit gate)**

| Deliverable | Path |
|-------------|------|
| CJ-KPI registry (62 definitions) | `backend/cj_metric_registry.py` |
| Calculation utilities | `backend/cj_metric_calc.py` |
| Service layer | `backend/cj_metric_service.py` |
| HTTP API | `backend/cj_metric_intel.py` → `/api/citizen-journey/kpis/*` |
| Registry browser | `frontend/src/pages/CitizenJourneyRegistry.js` → `/citizen-journey` |
| Reusable drill-down | `frontend/src/pages/CitizenJourneyKpi.js` → `/citizen-journey/kpi/:kpiId` |
| Shared filters | `frontend/src/components/citizen/CjMetricFilters.js` |
| Reusable KPI card | `frontend/src/components/citizen/CjKpiCard.js` |
| KPI registry doc | `docs/citizen-journey-kpi-registry.md` |
| Tests | `backend/test_cj_metric_registry.py`, `frontend/src/lib/cjMetricQuery.test.js` |

**Exit gate:** All 62 CJ-KPIs exist in governed registry with formulas, targets, metadata, API, and drill routes. Live values: mart-backed where `evaluate_from_mart` applies; remainder `pending_mart`.

**Next:** ~~Phase 2~~ → Phase 3 module dashboards.

---


**Audit date:** 2026-08-24  
**Auditor:** Phase 0 codebase inspection (no implementation changes)  
**Spec reference:** `Citizen_Journey_Experience_Analytics_IGR_Maharashtra.pdf` (target scope)  
**Repo:** `maha-nondani-ai` — FastAPI + React (CRA/craco) + MongoDB + Redis + Docker

---

## Executive summary

```text
CITIZEN JOURNEY & EXPERIENCE ANALYTICS – IMPLEMENTATION AUDIT

Target functional modules: 15

Fully implemented: 0
Partially implemented: 11
Placeholder: 1
Broken: 0
Missing: 3

Module completion: 24%

Target KPI / Metrics: 62

Fully implemented: 0
Partially implemented: 19
Placeholder: 5
Broken: 0
Missing: 38

KPI completion: 16%

Target dashboard / analytics capabilities: 48
Implemented: 11
Pending: 37

Backend/API readiness: 28%
Database/data-model readiness: 22%
Frontend readiness: 32%
Visualisation readiness: 34%
Drill-down readiness: 22%
AI/Analytics readiness: 8%
Testing readiness: 14%

OVERALL CITIZEN JOURNEY IMPLEMENTATION: 20%
```

### Scoring method

| Status | Weight used in % |
|--------|------------------|
| IMPLEMENTED | 100% |
| PARTIAL | 50% |
| PLACEHOLDER | 15% |
| BROKEN | 0% (flagged separately) |
| MISSING | 0% |

A KPI is **not** counted as implemented when only a static card or hard-coded overview value exists without a governed formula and data layer.

### Technology stack (detected — do not replace)

| Layer | Stack |
|-------|--------|
| Frontend | React 18, CRA + craco, JavaScript, custom `kit.js` design system, Tailwind-style CSS variables |
| Charts | Custom `frontend/src/components/viz/*` (Recharts-based: Funnel, Sankey, MatrixHeatmap, TrendChart, etc.) |
| Routing | React Router — `frontend/src/App.js` |
| Backend | FastAPI (`backend/server.py`) |
| Database | MongoDB (`backend/db.py`) — no ORM |
| Cache | Redis optional (`REDIS_URL`) |
| Auth/RBAC | JWT + `require_perm` / geo scope |
| Metrics layer | `metric_registry.py`, `metric_service.py`, `semantic/*`, `kpi_semantic.json` |
| Tests | pytest (backend), Jest (frontend), Playwright e2e |
| Deploy | `docker-compose.yml` — UI `:13000`, API `:18000` |

### Reusable infrastructure (extend, do not duplicate)

| Asset | Path | Reuse for CJ program |
|-------|------|----------------------|
| Generic KPI page | `frontend/src/pages/MetricDetail.js` | Drill-down framework (`/metrics/:metricId`) |
| Citizen overview | `frontend/src/pages/Citizen.js` | Module 1 shell |
| CIT metric family | `backend/metrics.py` CIT-01…CIT-08 | Partial analog to CJ KPIs (not CJ-KPI IDs) |
| Citizen helpers | `backend/cit_pay_asr.py` | Funnel, friction, CSAT series, overlays |
| Journey mart | `citizen_journey` collection in `backend/seed.py` | Statewide funnel/friction fixture |
| Semantic layer | `backend/semantic/{drill,filters,visuals}.py` | Filters, drill paths, visual templates |
| KPI intelligence docs | `docs/kpi-intelligence/*` | Governance pattern for Module 15 |
| Insight pack | `frontend/src/components/InsightPack.js` | Command-centre actions |
| Office module | `frontend/src/pages/Office.js` | Appointment/office analog (SRV/CAP) |
| DQA/SYS modules | `sys_dqa.py`, SYS-* metrics | Data-quality pattern (not CJ-specific) |

### Critical gaps

1. **No `CJ-KPI-001`…`CJ-KPI-062` registry** — only 8 catalog `CIT-*` IDs exist.
2. **No event-level journey mart** — single `citizen_journey` statewide document; no `Fact_Journey_Event`, no event catalogue.
3. **No dedicated CJ routes** — no `/citizen-journey/kpi/[kpiId]`; drill uses `/metrics/:metricId`.
4. **12 journey stages not modelled** — seed has 7 funnel stages; UI uses 5 friction stage labels.
5. **Hybrid/mock data** — `GET /api/citizen/overview` mixes DB funnel with hard-coded KPIs (`analytics.py` L787–798).
6. **10 of 15 functional modules missing or not dedicated** (digital, payment experience, incident/root-cause, etc.).

---

## Module audit

| ID | Module | Route | Frontend | API | Database | KPIs | Visuals | Filters | Drill-down | Tests | Status | Evidence | Gap |
|----|--------|-------|----------|-----|----------|------|---------|---------|------------|-------|--------|----------|-----|
| M1 | Citizen Experience Executive Command Centre | `/citizen` | `Citizen.js` — 8 KPI cards, 4 tabs | `GET /api/citizen/overview` | `citizen_journey` partial | 8 cards → REG/SRV/CIT IDs | Funnel, heatmap, trend, donut, bars, scatter | **None on page** | Via `metricHref` → `/metrics/*` | Screenshot e2e only | **PARTIAL** | `frontend/src/pages/Citizen.js`, `backend/analytics.py` L778–799 | Missing CEI trend, district map, incident impact, backlog, alerts, service comparison; KPI strip incomplete vs spec |
| M2 | Journey Funnel & Path Analytics | `/citizen` tab `funnel`; `/metrics/CIT-*` Sankey | Funnel viz; `MetricJourneyExtras` Sankey | Funnel from `citizen_journey`; drivers API | 7-stage seed funnel | CJ-001/002/004 analog | Funnel, Sankey | `journeyStage` on metric page only | Stage click → `journeyStage` filter | `test_cit_pay_asr.py` funnel overlay | **PARTIAL** | `seed.py` L281–288, `MetricExperience.js` | 12 lifecycle stages not implemented; no per-stage P75/P90/errors/complaints drill |
| M3 | Friction Analytics | `/citizen` tab `friction` | `MatrixHeatmap` 5×5 | `citizen_journey.frictions` | Seeded matrix | No CJ-055 composite | Heatmap only | **Not clickable** on Citizen page | Metric heatmap on `/metrics` | None for Citizen heatmap click | **PARTIAL** | `Citizen.js` L69–81, `cit_pay_asr.friction_heatmap` | No Stage×District/SRO/Device/Language matrix switching; no friction score |
| M4 | Digital Experience Analytics | — | — | — | — | CJ-015…022 | — | — | — | — | **MISSING** | No search/forms/auth pages or APIs | Entire module absent |
| M5 | Payment Experience | `/metrics/PAY-*`, `/metrics/CIT-07` | Metric pages only | `metric_service` PAY/CIT overlays | `registration_facts` challan fields | CJ-023…027 partial | Waterfall on PAY family | Metric filters | `/metrics/:id` | `test_cit_pay_asr.py` PAY overlay | **MISSING** | `metrics.py` PAY-01…05, CIT-07 | No dedicated payment experience page or CJ payment KPIs |
| M6 | Appointment & Office Experience | `/office`, `/metrics/SRV-*`, `/metrics/CAP-*` | `Office.js` | `/api/office/*` | `appointment_slots`, `registration_facts` | CJ-028…036 partial | Maps, range bars, simulation | Office scope | `metricHref` | `test_ops.py` | **PARTIAL** | `frontend/src/pages/Office.js` | Not integrated under citizen journey; lead time/booking conversion/reschedule missing |
| M7 | Call Centre & Support Analytics | `/citizen` tab `experience` | `CatBar` call drivers | Overview + `citizen_journey.call_drivers` | Seeded drivers | CJ-037…041 partial | CatBar, partial CIT-08 | None | `/metrics/CIT-08` | None | **PARTIAL** | `Citizen.js` L109–121, `seed.py` L298–300 | No FCR funnel, repeat-contact funnel, incident correlation |
| M8 | Grievance Intelligence | `/citizen` tab `themes`; `/metrics/CIT-01` | RankedBar themes | `GET /api/wave/citizen/grievances` **mock** | No grievances collection | CJ-042…046 partial | Pareto themes, hotspots hardcoded | None | `/metrics/CIT-01/02` | `test_cit_pay_asr` CIT-01 overlay | **PARTIAL** | `wave_ext.py` L129+, `cit_pay_asr.GRIEVANCE_THEMES` | Themes/lifecycle hardcoded; no resolution time, recurrence, spike index |
| M9 | Citizen Satisfaction & Feedback | `/citizen`, `/public`, `/metrics/CIT-03` | TrendChart CSAT/effort | Overview + overlay | `csat_trend`; `csat_responses` write-only | CJ-047…048 partial | Trend, Bullet on public | None on `/citizen` | `/metrics/CIT-03` | Overlay test | **PARTIAL** | `Citizen.js` L86–98, `PublicPortal.js` | Overview CSAT hardcoded 4.1; no CES governed KPI; cross-correlation scatter missing |
| M10 | Language & Accessibility Analytics | `/citizen` tab `experience` | Donut languages | `citizen_journey.languages` | Seeded shares | CJ-049 partial | Donut | **Excluded from filters** (by design) | Annotation only on metric page | None | **PARTIAL** | `FILTER_DIMENSION_REGISTRY.md`, `MetricExperience.js` | No language map, switch flow, or CJ-050 |
| M11 | Journey Mining & Cohort Analytics | `/citizen` tab `themes`; `/metrics/CIT-*` | Scatter cohorts; Sankey | Cohorts **hardcoded** in overview | No path mart | — | Scatter, Sankey | None | `journeyStage` only | None | **PARTIAL** | `analytics.py` L794–797, `Sankey.jsx` | No path mining, path graph, or governed cohort dimensions |
| M12 | Incident Correlation & Root Cause | — | — | — | `SYS-*` elsewhere | CJ-055/057 analogs missing | — | — | — | — | **MISSING** | SYS module separate (`sys_dqa.py`) | No citizen impact chain or root-cause decomposition |
| M13 | Improvement Backlog & Experimentation | `/citizen` tab `themes` | `DivergingBar` experiments | `GET /api/wave/citizen/experiments` **mock** | None | CJ-056 | DivergingBar only | None | None | None | **PLACEHOLDER** | `wave_ext.py` L149+ | No backlog, opportunity score, impact/effort matrix, experiment lifecycle |
| M14 | Data Quality & Observability | `/metrics/DQA-*`, `/metrics/SYS-*` | Metric pages | DQA/SYS APIs | `registration_facts.missing_fields` | CJ-058…062 | DQA heatmaps | Metric filters | `/metrics/:id` | `test_sys_dqa.py` | **PARTIAL** | `backend/sys_dqa.py` | Not scoped to citizen journey events; no event coverage/linking KPIs |
| M15 | KPI Governance / Metric Dictionary | `/metrics/:metricId` | MetricDetail + registries | `/api/metrics/*` | `kpi_semantic.json` | 8× `CIT-*` not 62× `CJ-KPI` | Per-family templates | URL filters | Generic drill | `test_metric_registry.py` | **PARTIAL** | `docs/kpi-intelligence/*`, `metric_registry.py` | Need `CJ-KPI` registry with 62 definitions |

---

## KPI audit (62 required)

| KPI ID | KPI | Module | Formula Implemented | API | DB | Visual | Drill-down | Status | File Evidence | Required Action |
|--------|-----|--------|---------------------|-----|-----|--------|------------|--------|---------------|-----------------|
| CJ-KPI-001 | Journey Starts | M1/M2 | Partial — funnel `count[0]` | Yes — overview | `citizen_journey.funnel` | KpiCard | `/metrics/REG-08` | **PARTIAL** | `analytics.py` L784–787, `Citizen.js` L49 | Add governed `CJ-KPI-001`; align REG-08 vs journey starts |
| CJ-KPI-002 | Journey Completion Rate | M1/M2 | Partial — end/start from funnel | Yes | `citizen_journey` | KpiCard | `/metrics/SRV-01` | **PARTIAL** | `analytics.py` L787 | Register formula; dedicated drill |
| CJ-KPI-003 | Abandonment Rate | M1/M2 | Partial — 100−completion; CIT-05 overlay | Yes | `citizen_journey` | KpiCard | `/metrics/CIT-05` | **PARTIAL** | `cit_pay_asr.overlay_from_citizen` | Govern CJ-003; unify with CIT-05 |
| CJ-KPI-004 | Stage Conversion Rate | M2 | Partial — derivable from funnel rows | Drivers only | `citizen_journey.funnel` | Funnel | Stage filter partial | **PARTIAL** | `cit_pay_asr.journey_funnel` | Expose per-stage conversion API + drill |
| CJ-KPI-005 | Stage Drop-Off Rate | M2 | Not exposed | No | Funnel data exists | Funnel implicit | No | **MISSING** | — | Calculate and surface per stage |
| CJ-KPI-006 | First-Time Completion Rate | M1 | **Hardcoded** 81.3 on overview | Partial — SRV-02 catalog | No journey-level FTR | KpiCard | `/metrics/SRV-02` | **PLACEHOLDER** | `analytics.py` L789 | Implement from journey mart; remove hardcode |
| CJ-KPI-007 | End-to-End Journey Time | M1 | **Hardcoded** 6.4d; SRV-11 analog | Partial | No timestamps | KpiCard | `/metrics/SRV-11` | **PLACEHOLDER** | `analytics.py` L789 | Fact journey timestamps; P50/P75/P90/P95 |
| CJ-KPI-008 | Digital Task Completion Rate | M1 | **Hardcoded** 68.7; SRV-10 analog | Partial | No task events | KpiCard | `/metrics/SRV-10` | **PLACEHOLDER** | `analytics.py` L790 | Event-based digital completion |
| CJ-KPI-009 | Citizen Effort Index | M1 | **Hardcoded** 2.9; semantic_gap vs CIT-06 | Partial | `csat_trend.effort` series | KpiCard | `/metrics/CIT-06` | **PLACEHOLDER** | `analytics.py` L790, `kpi_governance.py` | Configurable 0–100 composite per spec |
| CJ-KPI-010 | Repeat Visit Rate | M2/M6 | No | No | No | — | — | **MISSING** | — | Office visit facts + formula |
| CJ-KPI-011 | Repeat Contact Rate | M7 | No | No | No | — | — | **MISSING** | — | Link calls to journeys |
| CJ-KPI-012 | Retry Rate | M3 | No | No | No | — | — | **MISSING** | — | Journey retry events |
| CJ-KPI-013 | Correction Rate | M4 | No | No | `registration_facts` partial | — | — | **MISSING** | — | Form correction events |
| CJ-KPI-014 | Resubmission Rate | M4 | No | No | No | — | — | **MISSING** | — | Resubmission events |
| CJ-KPI-015 | Search Success Rate | M4 | No | No | No | — | — | **MISSING** | — | Search event mart |
| CJ-KPI-016 | Zero-Result Search Rate | M4 | No | No | No | — | — | **MISSING** | — | Search event mart |
| CJ-KPI-017 | Search Reformulation Rate | M4 | No | No | No | — | — | **MISSING** | — | Search sequences |
| CJ-KPI-018 | Form Completion Rate | M4 | No | No | No | — | — | **MISSING** | — | Form events |
| CJ-KPI-019 | Field-Level Error Rate | M4 | No | No | No | — | — | **MISSING** | — | Field error events |
| CJ-KPI-020 | Save-and-Resume Rate | M4 | No | No | No | — | — | **MISSING** | — | Form save events |
| CJ-KPI-021 | Authentication Success Rate | M4 | No | No | No | — | — | **MISSING** | — | Auth events |
| CJ-KPI-022 | OTP Failure Rate | M4 | No | No | No | — | — | **MISSING** | — | OTP events |
| CJ-KPI-023 | Payment Success Rate | M5 | No CJ formula | Partial — PAY-02 deface ≠ success | `registration_facts` | PAY waterfall | `/metrics/PAY-*` | **MISSING** | `metrics.py` PAY IDs | Payment attempt/success events |
| CJ-KPI-024 | Payment Failure Rate | M5 | Catalog CIT-07 certify only | `/api/metrics/CIT-07` | No pay_fail events | Metric page | `/metrics/CIT-07` | **PARTIAL** | `metrics.py` L156 | Wire to payment facts |
| CJ-KPI-025 | Payment Retry Rate | M5 | No | No | No | — | — | **MISSING** | — | Payment retry events |
| CJ-KPI-026 | Payment Reconciliation Delay | M5 | No | Partial — PAY-05 gap | `registration_facts` | — | `/metrics/PAY-05` | **MISSING** | — | Timestamp delta P50/P90 |
| CJ-KPI-027 | Payment-Induced Abandonment | M5 | No | No | No | — | — | **MISSING** | — | Journey + payment join |
| CJ-KPI-028 | Appointment Availability Rate | M6 | Partial — SRV-06 utilisation analog | `/api/office/*` | `appointment_slots` | Office charts | `/metrics/SRV-06` | **PARTIAL** | `Office.js`, `seed.py` slots | Slot search vs eligible slot formula |
| CJ-KPI-029 | Appointment Lead Time | M6 | No | No | Partial appointment fields | — | — | **MISSING** | `registration_facts.appointment_*` | Booking lead time distribution |
| CJ-KPI-030 | Booking Conversion Rate | M6 | No | No | Partial | — | — | **MISSING** | — | Booking funnel |
| CJ-KPI-031 | Reschedule Rate | M6 | No | No | No | — | — | **MISSING** | — | Appointment events |
| CJ-KPI-032 | Cancellation Rate | M6 | No | No | No | — | — | **MISSING** | — | Appointment events |
| CJ-KPI-033 | No-Show Rate | M6 | Partial — SRV-07 | `/api/office/*` | `registration_facts` | Office KpiCard | `/metrics/SRV-07` | **PARTIAL** | `Office.js` L58 | Align with CJ registry |
| CJ-KPI-034 | Office Waiting Time | M6 | Partial — SRV-04 median wait | Office API | SRO wait fields | Map, RangeBar | `/metrics/SRV-04` | **PARTIAL** | `Office.js` L52 | P90 reporting per spec |
| CJ-KPI-035 | Office Service Time | M6 | No | No | No | — | — | **MISSING** | — | service_start/end facts |
| CJ-KPI-036 | Office First-Time-Right Rate | M6 | Partial — SRV-02 | Office API | SRO `first_time_right` | KpiCard | `/metrics/SRV-02` | **PARTIAL** | `Office.js`, `seed.py` SROs | Office-specific CJ drill |
| CJ-KPI-037 | Calls per 1,000 Journeys | M7 | No | Partial — call_drivers volume only | Seeded drivers | CatBar | — | **MISSING** | `seed.py` L298 | Link calls to journey_id |
| CJ-KPI-038 | First Contact Resolution | M7 | Certify CIT-08 constant | `/api/metrics/CIT-08` | No FCR cases | Metric page | `/metrics/CIT-08` | **PARTIAL** | `metrics.py` L157 | Real FCR calculation |
| CJ-KPI-039 | Average Handling Time | M7 | No | No | No | — | — | **MISSING** | — | Call handle time facts |
| CJ-KPI-040 | Avoidable Call Rate | M7 | Partial — seed `avoidable` % | Overview | `call_drivers` seed | CatBar | — | **PARTIAL** | `seed.py` L298 | Classification + governed KPI |
| CJ-KPI-041 | Self-Service Resolution Rate | M7 | No | No | No | — | — | **MISSING** | — | Self-service events |
| CJ-KPI-042 | Grievance Rate | M8 | Partial — CIT-01 open count | `/api/metrics/CIT-01` | `sros.grievances` partial | RankedBar | `/metrics/CIT-01` | **PARTIAL** | `cit_pay_asr.overlay_from_citizen` | Per 1,000 transactions formula |
| CJ-KPI-043 | Grievance Resolution Time | M8 | No | No | No | — | — | **MISSING** | — | Grievance lifecycle timestamps |
| CJ-KPI-044 | Grievance Recurrence Rate | M8 | No | No | No | — | — | **MISSING** | — | Recurrence tracking |
| CJ-KPI-045 | Complaint Severity Index | M8 | No | No | No | — | — | **MISSING** | — | Weighted composite |
| CJ-KPI-046 | Complaint Spike Index | M8 | No | No | No | Hotspots hardcoded | — | **MISSING** | `analytics.py` L798 | Anomaly detection |
| CJ-KPI-047 | CSAT | M9 | Partial — CIT-03 overlay; overview **hardcoded 4.1** | Overview + metrics | `csat_trend` | TrendChart | `/metrics/CIT-03` | **PARTIAL** | `cit_pay_asr.csat_series` | Remove hardcode; 4–5 scale formula |
| CJ-KPI-048 | Citizen Effort Survey Score | M9 | Partial — effort in `csat_trend` | Overview series | `csat_trend.effort` | TrendChart | — | **PARTIAL** | `seed.py` L296–297 | Governed CES KPI + distribution |
| CJ-KPI-049 | Language Demand Share | M10 | Partial — seeded shares | Overview | `citizen_journey.languages` | Donut | Annotation only | **PARTIAL** | `Citizen.js` L99–108 | District/service breakdowns |
| CJ-KPI-050 | Language Switch Rate | M10 | No | No | No | — | — | **MISSING** | — | Session language-switch events |
| CJ-KPI-051 | Technical Error Rate | M12 | Partial — SYS-02 5xx analog | `/api/metrics/SYS-02` | Connector sync | SYS panels | `/metrics/SYS-02` | **PARTIAL** | `sys_dqa.py`, `SEED_FIELD_HOLD.md` | Citizen-weighted view |
| CJ-KPI-052 | Error-Induced Abandonment | M12 | No | No | No | — | — | **MISSING** | — | Error + abandon join |
| CJ-KPI-053 | Citizen-Weighted Availability | M12 | No | No | No | — | — | **MISSING** | — | Exposure-based availability |
| CJ-KPI-054 | Page/API Latency | M12 | Partial — SYS telemetry | SYS metrics | Connector rows | SYS charts | `/metrics/SYS-*` | **PARTIAL** | `seed.py` connectors | P50–P95 by page/API/citizen context |
| CJ-KPI-055 | Journey Friction Score | M3 | No composite | Friction cells only | `frictions[]` values | Heatmap cells | Not clickable on `/citizen` | **MISSING** | `cit_pay_asr.friction_heatmap` | Configurable composite 0–100 |
| CJ-KPI-056 | Experience Opportunity Score | M13 | No | Mock experiments only | None | — | — | **MISSING** | — | Impact×severity÷effort model |
| CJ-KPI-057 | Citizen Experience Index | M1 | No | No | No | — | — | **MISSING** | — | Leadership composite |
| CJ-KPI-058 | Event Coverage | M14 | No | No | No | — | — | **MISSING** | — | Event catalogue vs instrumented |
| CJ-KPI-059 | Journey Linking Rate | M14 | No | No | No | — | — | **MISSING** | — | journey_id stitch quality |
| CJ-KPI-060 | Missing Event Rate | M14 | No | Partial — DQA missing fields | `registration_facts` | DQA heatmap | `/metrics/DQA-*` | **MISSING** | `sys_dqa.py` | CJ event-level DQ |
| CJ-KPI-061 | Duplicate Event Rate | M14 | No | No | No | — | — | **MISSING** | — | Dedup monitoring |
| CJ-KPI-062 | Classification Confidence | M14 | No | Mock sentiment on themes | No labels | RankedBar sentiment | — | **MISSING** | `wave_ext.py` grievances | NLP pipeline + validation metrics |

---

## Journey stages (target 12)

| # | Stage | Status | Evidence |
|---|-------|--------|----------|
| 1 | Information Discovery | **PARTIAL** | Seed: "Information / Search" (`seed.py` L282) |
| 2 | Service Selection | **MISSING** | — |
| 3 | Preparation | **PARTIAL** | Seed: "Document Prep" |
| 4 | Authentication | **MISSING** | No stage/events |
| 5 | Application / Forms | **PARTIAL** | Seed: "Online Data Entry" |
| 6 | Payment | **PARTIAL** | Seed + friction label "Payment" |
| 7 | Appointment | **PARTIAL** | Seed + friction label "Appointment" |
| 8 | Office Visit | **PARTIAL** | Seed + `Office.js` |
| 9 | Registration Completion | **PARTIAL** | Seed: "Registration Complete" |
| 10 | Search / Download | **MISSING** | — |
| 11 | Support / Grievance | **PARTIAL** | Call drivers, grievance themes (mock) |
| 12 | Resolution / Feedback | **MISSING** | CSAT trend only |

**Supported: 7/12 (partial) — 58% stage coverage, 0% with full stage analytics**

---

## API inventory (citizen-related)

| Endpoint | File | Data quality |
|----------|------|--------------|
| `GET /api/citizen/overview` | `analytics.py` | Hybrid DB + hardcoded KPIs |
| `GET /api/wave/citizen/grievances` | `wave_ext.py` | Mock themes |
| `GET /api/wave/citizen/experiments` | `wave_ext.py` | Mock experiments |
| `GET /api/wave/citizen/nps` | `wave_ext.py` | Mock NPS series |
| `GET /api/mods/citizen/journey-events` | `mods_ext.py` | Mock sandbox |
| `GET /api/mods/citizen/csat` | `mods_ext.py` | Mock |
| `POST /api/mods/citizen/csat/submit` | `mods_ext.py` | Real write → `csat_responses` (unused in reads) |
| `GET /api/metrics/CIT-*/*` | `metric_intel.py` | Certify + partial overlay |
| `GET /api/office/*` | `analytics.py` | SRO/office mart (adjacent) |

---

## AI / analytics capabilities

| Capability | Status | Evidence |
|------------|--------|----------|
| AI-1 Grievance topic classification | **PLACEHOLDER** | Static themes in `wave_ext.py`; sentiment string only |
| AI-2 Call reason classification | **MISSING** | — |
| AI-3 Emerging topic detection | **MISSING** | — |
| AI-4 Abandonment analytics | **MISSING** | — |
| AI-5 Journey mining | **PARTIAL** | Sankey from funnel counts only |
| AI-6 Incident correlation | **MISSING** | — |
| AI-7 Root-cause decomposition | **MISSING** | — |
| AI-8 Improvement prioritisation | **MISSING** | — |

---

## Prioritised implementation gap list

### P0 — Foundation (Phase 1–2)

1. Create `docs/citizen-journey-kpi-registry.md` + backend `cj_metric_registry.py` with all 62 `CJ-KPI` definitions.
2. Reuse `/metrics/:metricId` drill framework OR add `/citizen-journey/kpi/:kpiId` wrapper — **do not** create 62 copy-paste pages.
3. Implement `Fact_Citizen_Journey` / `Fact_Journey_Event` (or Mongo collections) + event catalogue + deterministic seed.
4. Replace hardcoded values in `analytics.citizen_overview` with registry calculations.

### P1 — Core modules (Phase 3–6)

5. Expand M1 Executive Command Centre to full KPI strip + district map + alerts/backlog placeholders wired to data.
6. Model 12 journey stages with per-stage conversion, duration percentiles, drill routes.
7. M3 friction heatmap — matrix switcher + clickable cells + CJ-055 composite.
8. M4 Digital Experience page (search, forms, auth).
9. M5 Payment Experience page (dedicated, not only PAY-* metric pages).
10. M6 Integrate appointment/office CJ KPIs under citizen program.

### P2 — Voice & intelligence (Phase 7–8)

11. M7–M10 call, grievance, satisfaction, language modules with governed KPIs.
12. M11 journey mining + cohorts from event mart.
13. M12 incident correlation + root-cause views.
14. M13 improvement backlog + experiments (replace mock wave endpoints).

### P3 — Hardening (Phase 9) ✅

15. Formula tests for all 62 KPIs; Playwright citizen journey paths; RBAC; a11y. **Done 2026-08-24.**
16. Rerun this audit — target 100% IMPLEMENTED per Definition of Done.

---

## External integration blockers (not counted as code failures)

| Blocker | Mitigation already possible |
|---------|----------------------------|
| Production CRM / grievance system | Adapter + `citizen_journey` / grievance facts seed |
| Live call-centre CDR | Mock `Fact_Call` + interface contract |
| Production payment gateway telemetry | Extend `registration_facts` payment fields |
| PAdES / PKI | N/A for CJ program |
| Signed pdf-dict-v2 | N/A — use `CJ-KPI` namespace separately |

---

*Phase 0 complete. Do not treat this audit as implementation. Next step: Phase 1 — CJ-KPI semantic layer and registry.*
