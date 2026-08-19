# API contracts

All routes under `/api/metrics`, JWT required. Implemented by `MetricService` (`backend/metric_service.py`).

## Query parameters

Validated against the metric filter pack. Unsupported dimensions return **400** `invalid_filter`.

| Param | Notes |
|-------|--------|
| `fy`, `period` | FY like `2025-26`. `period` may alias `fy`. |
| `from`, `to` | ISO dates; max range 366 days. |
| `geoLevel`, `geoKey` | `state\|division\|district\|sro`. Hidden filters; still accepted. |
| `division`, `district`, `sro` | Rejected if not in the metric's supported/hidden set. Out-of-jurisdiction → **403** `unauthorized_scope`. |
| `dimension`, `group_by` | Must be a supported filter or drill level. |
| `compare_to`, `compareFy` | Prior FY for `/compare`. |
| `article`, `urbanRural`, plus metric-specific keys | Must be in the metric's supported filters. |
| `limit`, `offset` | Exceptions only. `limit` default 25, max 100. Response includes `count` (page size) and `total` (full queue) when the family is paged in memory. |

Statewide `geoLevel=state` for a district user is **clamped** to their district (not 403), so `/metrics/:id` still loads.

## Errors

`detail` is `{ code, message, metric_id?, … }`.

| code | HTTP |
|------|------|
| `unknown_metric` | 404 |
| `deprecated_metric` | 410 (retired id with no alias; aliases still 200) |
| `invalid_filter` | 400 |
| `unauthorized` | 403 (module) |
| `unauthorized_scope` | 403 (geo) |
| `data_unavailable` | 422 (reserved; empty scope today returns 200 + `degraded`) |
| `stale_data` | 409 (reserved; payload uses `stale: false` today) |
| `calculation_failure` | 500 |

## Endpoints

**List** `GET /api/metrics?domain=&module=&q=`  
→ `{ metrics: [{id,label,unit,domain,module,certified,page_modules}], count }`

**Definition** `GET /api/metrics/{id}`  
Unknown → 404. Alias → `canonical_id` + `alias_of` + `deprecated_alias`. Audit: `view_deprecated_alias`.

**Summary** `GET /api/metrics/{id}/summary`  
→ `MetricSummaryResponse` including `summary.value`, `current_value`, `formatted`, `status`, `clamped`.

**Series / breakdown / geo / distribution / drivers / exceptions / evidence / lineage / compare / related**
Same paths as before. Exceptions include `limit`/`offset` plus `total` when known. Evidence/exceptions are RBAC-filtered and audit-logged.

**Narrative** `POST /api/metrics/{id}/narrative` — same RBAC as summary. Returns `reply`, `official_value`, `formula`, `generated: true`, `live` (true when Mistral rewrite succeeded), `source` (`mistral` | `template`), `disclaimer`. Template fallback is unchanged when the key is missing or the live call fails. Decision-support only.  
**Actions** `POST /api/metrics/{id}/actions` (`cases:write`)  
**Drivers** `GET /api/metrics/{id}/drivers` — REV/REG mix+waterfall; SRV/PEN/CAP operational pack; RSK/NW reason Pareto, leakage waterfall (analytics shares), review funnel (case mart only — not screened volume), recovery pipeline (`confirmed_exposure * 0.35`), `network_graph` (masked nodes). NW `dimension=transaction` reads `network_transactions` (projected from transacted edges) with edge fallback.  
**Simulate** `POST /api/metrics/{id}/simulate` — SRV/PEN/CAP: `{ sro_code, added_staff, added_counters, extended_hours, redistribute }` (office_simulate). ASR (ZONE/PEER/AREA): `{ zone_code, proposed_change_pct }` (same formula as `/api/asr/simulate`). Response is labelled simulation vs observed; human review required.

**Export** (`{module}:export`, audited) — current FY/geo/article filters. Preamble always includes metric id/label, formula, certification, version, FY, scope, timestamp, filter string. Body: district overlay.  
- `GET /api/metrics/{id}/export.csv`  
- `GET /api/metrics/{id}/export.xlsx` — OOXML workbook  
- `GET /api/metrics/{id}/export.pdf` — native PDF binary from the report service (unsigned; not PAdES). Same preamble as CSV/XLSX. Letterhead HTML remains `GET /api/export/office/scorecard.html`.

**Certify** `GET /api/certify/status` includes `rsk04_field_mapping` (dual-read), `overlay_hold_ids` (`CIT-06`, `PEER-03`, `NW-03`, `NW-05`, `NW-06`), `report_pack` (`pdf_binary: true`, `pdf_signed: false`), and `seed_field_hold` (beneficiary / bank-name / wait_p95 / http_5xx not invented).

**Workspaces** `GET /api/certify/workspaces/{id}` tiles keep catalog `id` and may include `meta.collision_status`. MIS items may include `collision_status`. Href is always `/metrics/{id}` — IDs are not renamed.

**Dictionary** `GET /api/certify/status.dictionary` reports `live: pdf-dict-v1`, `v2_signed: false`. Proposed IDs (e.g. PAY-06) are not in the catalog until a signed bump.
