# KPI data dictionary

Field definitions for governed metric records (`get_governed_metric`).

| Field | Meaning |
|-------|---------|
| id / canonical_id | Governed identifier (`REV-06`). Catalog keys are never silently renamed. |
| aliases / deprecated_aliases | Incoming legacy field names and display labels |
| requested_id | Path parameter before alias resolve |
| name / short_name / label | Display name from catalog |
| description / formula | Documented calculation (PDF dictionary). Not invented in this program. |
| numerator / denominator | Split from formula when `/` is present |
| unit / format | ₹ Cr, %, count, days, index, … |
| domain | ID prefix (REV, REG, ZONE, PEAK, SRO, …) |
| family | Governed family (ASR wraps ZONE/PEER/AREA) |
| module | RBAC module (`executive`, `risk`, `refund`, …) |
| workspace | Primary executive workspace when listed |
| aggregation / grain | How the snapshot rolls up |
| dimensions / default_dimensions | Allowed filters |
| drill_hierarchy | state → division → district → sro → entity |
| source_systems / source_datasets | Lineage (districts, revenue_series, registration_facts) |
| refresh_frequency / as_of | Staleness contract |
| target_definition / status_thresholds / directionality | Status bands |
| primary_visual / secondary_visuals / page_modules | MetricDetail sections |
| owner / technical_owner / data_steward | Accountability |
| certification_status | Phase A certify freeze membership |
| metric_version / effective_from / effective_to | `pdf-dict-v1` until a signed bump |
| related_metrics / driver_metrics / dependent_metrics | Graph of peers |
| permissions / pii_classification | RBAC + data class |
| active / experimental / deprecated | Lifecycle |

Value grain: district mart unless MIS `registration_facts` is used for extras.

Collisions (same ID, different meaning) are **not** merged. See `KPI_CROSSWALK.md` and `backend/config/kpi_crosswalk.json`.
