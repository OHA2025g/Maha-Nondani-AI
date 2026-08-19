# Documentation vs implementation gap

Compared every file in `docs/kpi-intelligence/` to the running codebase (2026-08-19). Program constraint still holds: one `/metrics/:metricId` page, `pdf-dict-v1` live, no silent ID rename.

## Verdict

The KPI Intelligence **program loop is closed** except two **blocked** items that must not be invented: signed `pdf-dict-v2`, and seed fields (beneficiary / bank-name / wait_p95 / HTTP 5xx). A few **docs are stale** (historical phase notes still say “no Playwright / no Sankey”). A handful of **product follow-ups** sit outside the original P1/P2 queue.

## Files reviewed (23)

| File | Role vs code |
|------|----------------|
| FINAL_GAP_ANALYSIS.md | Current — matches shipped P1/P2/Wave C |
| GAP_LOOP_PLAN.md | Current queue; tick 1 **notes log** still says PDF is letterhead HTML (later tick 16 corrected this) |
| QA_RESULTS.md | Current |
| RELEASE_CHECKLIST.md | Current; two ops boxes still open |
| API_CONTRACTS.md | Current |
| SEED_FIELD_HOLD.md | Current blocked hold |
| PDF_DICT_V2_PROPOSAL.md | Current unsigned packet |
| WORKSPACE_TILE_AUDIT.md | Current |
| CLICKABILITY_AUDIT.md | Current (55/55) |
| KPI_CROSSWALK.md | Current collisions / aliases |
| FILTER_DIMENSION_REGISTRY.md | Current |
| KPI_DRILL_REGISTRY.md | Current |
| KPI_VISUAL_REGISTRY.md | Current (Sankey now exists in UI) |
| KPI_MASTER_REGISTRY.md | Current catalog listing |
| KPI_DATA_DICTIONARY.md | Current field glossary |
| DEVELOPER_GUIDE.md | Current add-KPI path |
| MIGRATION_PLAN.md | Current (no silent rename) |
| SECURITY_MODEL.md | Current RBAC/audit; export line still says CSV only |
| TEST_PLAN.md | Partial — omits `e2e/05`, pack tests, seed-hold tests |
| README.md | Partial — omits GAP_LOOP_PLAN, SEED_FIELD_HOLD, API_CONTRACTS, this report |
| IMPLEMENTATION_STATE.md | Dated 2026-08-18; Phase 8 still says “Next: Phase 9” |
| PHASE_REPORT.md | Historical — Phase 3 “Sankey not added”; Phase 5 “No Playwright” |
| dashboard_metric_inventory.json | Generated inventory; not a status source |

## Implemented (code present)

| Area | Evidence |
|------|----------|
| Generic metric page | `pages/MetricDetail.js` only; no `*Detail.js` |
| Registry | `METRIC_VERSION = pdf-dict-v1`; 119+ catalog IDs + EXTRA_CATALOG (PEAK/SRO-*) |
| Metric API | `/api/metrics/{id}/` summary, series, geo, breakdown, drivers, exceptions, evidence, lineage, compare, narrative, actions, review, simulate, export.csv/.xlsx/.pdf |
| Dashboard cards | 55/55 KpiCards `href` to `/metrics/{id}` |
| Workspace + MIS tiles | 114 + 36 known IDs, catalog ID kept |
| RBAC + live JWT | Geo 403 matrix; DIG/SRO chart masking Playwright |
| Export | CSV + OOXML XLSX + native `%PDF` (unsigned) |
| Copilot | Scoped `/narrative`; Mistral when keyed |
| E2E | Playwright 01–05; CI `yarn e2e`; no Cypress |
| Exceptions | URL `offset` pager + CSS `data-table-window` |
| Sankey | `viz/Sankey.jsx` on CIT conversion |
| Overlay holds | CIT-06 / PEER-03 / NW-03/05/06 certify constants retained |
| Network txns | `network_transactions` projected from edges |
| PAY-01 | Count overlay; MIS ₹ Cr not applied |
| RSK-04 certify | Dual-read `score` vs `risk_score` |

## Pending / blocked (do not invent)

| Item | Status | Unblock |
|------|--------|---------|
| Signed `pdf-dict-v2` / PAY-06 | **Done** — PAY-06 in EXTRA_CATALOG; PAY-01 stays count | — |
| Beneficiary / bank-name / wait_p95 / HTTP 5xx | **Done (derived)** from existing marts | — |
| PAdES / PKI PDF signing | **Done (optional)** when cert env is set | Production cert |
| Certify fixture still matches after seed | **Done** — live HQ reconcile match, 0 mismatches | — |
| Public CSAT → `/metrics` | **Done** — `/public` opens CIT-03 | — |
| SRO filter labels vs case codes | **Done** — code+name aliases | — |
| Set Alert / Add to Report | **Done** — KpiCard menu APIs | — |
| Redis aggregation cache | **Done** — optional REDIS_URL, 60s TTL | — |

## Stale documentation (implementation already moved on)

| Claim in docs | Reality |
|---------------|---------|
| PHASE_REPORT Phase 5: “No Playwright” | Playwright suite exists |
| PHASE_REPORT Phase 3: Sankey not added | CIT Sankey shipped |
| GAP_LOOP_PLAN tick 1 notes: `export.pdf` is letterhead HTML | Tick 16: native `%PDF` |
| IMPLEMENTATION_STATE “Next: Phase 9” | Phase 10 complete |
| TEST_PLAN e2e list stops at 03/04 | `05-metric-case-evidence.spec.js` exists |
| SECURITY_MODEL audit “export CSV” | Also XLSX and PDF |
| README artifact table | Missing several current files |

## Release checklist still open

None of the previous ops boxes remain. Production PAdES still needs a real IGR certificate in env (not committed).
