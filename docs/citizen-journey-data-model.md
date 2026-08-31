# Citizen Journey Data Model (Phase 2)

## Collections

### `cj_journeys`
One document per pseudonymous citizen journey.

| Field | Type | Description |
|-------|------|-------------|
| `journey_id` | string | Pseudonymous ID (`JNY-…`), unique |
| `session_id` | string | Browser/session correlation |
| `fy` | string | Financial year filter |
| `district`, `division`, `sro` | string | Geographic scope |
| `service_type` | string | Sale Deed, Gift, etc. |
| `channel` | string | `online`, `counter`, `assisted` |
| `device`, `browser`, `os` | string | Client context |
| `language` | string | UI language |
| `outcome` | string | `completed` \| `abandoned` |
| `first_time_right` | bool | No rework on completion |
| `attempt_count` | int | Submission attempts |
| `digital` | bool | Online channel flag |
| `started_at`, `completed_at` | ISO datetime | Journey bounds |
| `duration_hours` | float | End-to-end duration |
| `schema_version` | string | `cj-event-v1` |

**Indexes:** `journey_id` (unique), `(district, fy)`, `outcome`.

### `cj_journey_events`
Fact table — one row per instrumented event.

| Field | Type | Description |
|-------|------|-------------|
| `event_id` | string | UUID, unique |
| `event_name` | string | Catalogue name |
| `journey_id` | string | FK to `cj_journeys` |
| `timestamp` | ISO datetime | Event time |
| `journey_stage` | string | One of 12 governed stages |
| `district`, `division`, `sro` | string | Denormalized filters |
| `channel`, `device`, `browser`, `language` | string | Context |
| `status` | string | `ok`, `fail`, `abandoned`, etc. |
| `error_code` | string | Optional failure code |
| `csat`, `effort` | number | On `feedback_submitted` only |

**Indexes:** `event_id` (unique), `(journey_id, timestamp)`, `(event_name, district)`, `journey_stage`.

### `citizen_journey` (legacy statewide doc)
Retained for `/citizen/overview` compatibility. Mart sync writes:

- `funnel_12` — 12-stage counts from mart
- `funnel` — alias of `funnel_12` when mart present
- `mart_rollups` — cached `compute_rollups()` snapshot
- `mart_version` — `cj-event-v1`

## 12-Stage Lifecycle

1. Information Discovery  
2. Service Selection  
3. Preparation  
4. Authentication  
5. Application / Forms  
6. Payment  
7. Appointment  
8. Office Visit  
9. Registration Completion  
10. Search / Download  
11. Support / Grievance  
12. Resolution / Feedback  

## Journey stitching

`stitch_journey_path(events)` orders events by `timestamp`, attaches governed `journey_stage`, and powers:

- `GET /api/citizen-journey/journeys/{journey_id}/path`
- 12-stage funnel rollups in `compute_rollups()`

## Rollups

`compute_rollups(params)` aggregates journeys and events for KPI evaluation. Filters: `district`, `division`, `sro`, `channel`, `device`, `language`, `fy`.

Returns counts, `funnel_12`, CSAT/effort arrays, language distribution, and DQ metrics (`event_coverage_pct`, `journey_linking_pct`, etc.).

## Seeding

- `seed_cj_journey_mart(journey_count=2500)` — deterministic pseudonymous data
- `ensure_cj_journey_mart()` — called on startup and after full seed
- No citizen PII; `journey_id` is a hashed pseudonym

## API (Phase 2)

| Endpoint | Purpose |
|----------|---------|
| `GET /api/citizen-journey/stages` | 12-stage list |
| `GET /api/citizen-journey/events/catalogue` | Event dictionary |
| `GET /api/citizen-journey/journeys/{id}/path` | Stitched path |
| `GET /api/citizen-journey/data-quality` | DQ report |
| `GET /api/citizen-journey/kpis/{id}/summary` | Mart-backed KPI values |
