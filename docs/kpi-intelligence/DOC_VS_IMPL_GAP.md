# Documentation vs implementation gap

Compared `docs/kpi-intelligence/` to the running codebase (**2026-08-20**). Program constraint still holds: one `/metrics/:metricId` page, `pdf-dict-v1` live, no silent ID rename.

## Verdict

The KPI Intelligence **program loop is closed**, including gap-loop waves A–C and the **10-phase drill/visual plan (P1–P10)**. Remaining holds are product/ops only: full signed `pdf-dict-v2` cutover (unsigned proposal; **PAY-06** already in EXTRA_CATALOG), and production PAdES cert (optional when env is set). Doc sync on this date cleared the previous stale status lines (README / TEST_PLAN / SECURITY_MODEL / IMPLEMENTATION_STATE / PHASE_REPORT Phase 10 / QA_RESULTS).

## Files reviewed

| File | Role vs code |
|------|----------------|
| FINAL_GAP_ANALYSIS.md | Current — P1/P2/Wave C + PAY-06 / derived seed |
| GAP_LOOP_PLAN.md | Closed queue; historical tick notes retained |
| QA_RESULTS.md | Current (2026-08-20) |
| RELEASE_CHECKLIST.md | Current; production PAdES needs real cert |
| API_CONTRACTS.md | Current |
| SEED_FIELD_HOLD.md | Current — derived substitutes |
| PDF_DICT_V2_PROPOSAL.md | Unsigned packet; PAY-06 allocated separately |
| WORKSPACE_TILE_AUDIT.md | Current |
| CLICKABILITY_AUDIT.md | Current (55/55) |
| KPI_CROSSWALK.md | Current collisions / aliases |
| FILTER_DIMENSION_REGISTRY.md | Current |
| KPI_DRILL_REGISTRY.md | Current (incl. CIT session analogue, NW-02↔RSK-04) |
| KPI_VISUAL_REGISTRY.md | Current |
| KPI_MASTER_REGISTRY.md | Current catalog listing |
| KPI_DATA_DICTIONARY.md | Current field glossary |
| DEVELOPER_GUIDE.md | Current add-KPI path |
| MIGRATION_PLAN.md | Current (no silent rename) |
| SECURITY_MODEL.md | Current — export audit CSV/XLSX/PDF |
| TEST_PLAN.md | Current — e2e 03/04/05, pack, seed-hold |
| README.md | Current artifact index |
| IMPLEMENTATION_STATE.md | Current — program complete; P10 decisions |
| PHASE_REPORT.md | Historical phases + Phase 10 closeout refreshed |
| DOC_VS_IMPL_GAP.md | This file |
| dashboard_metric_inventory.json | Generated inventory; not a status source |

## Implemented (code present)

| Area | Evidence |
|------|----------|
| Generic metric page | `pages/MetricDetail.js` only |
| Registry | `METRIC_VERSION = pdf-dict-v1`; catalog + EXTRA_CATALOG (incl. PAY-06) |
| Metric API | Full `/api/metrics/{id}/…` surface incl. export.csv/.xlsx/.pdf |
| Dashboard / workspace tiles | 55/55 KpiCards; workspace sparks; MIS tiles |
| RBAC + live JWT | Geo 403 matrix; DIG/SRO Playwright |
| Export | CSV + OOXML XLSX + native `%PDF` (+ chart table mode) |
| E2E | Playwright 01–08; map/heatmap in `03`; case evidence in `05` |
| Drill/visual P1–P10 | Guardrails through Command Centre / last-mile / hardening |
| Seed fields | Derived (not invented); certify `derived: true` |

## Pending / blocked (do not invent)

| Item | Status | Unblock |
|------|--------|---------|
| Full signed `pdf-dict-v2` cutover | **Blocked unsigned** | Product-signed dictionary |
| PAY-06 amount ID | **Done** — EXTRA_CATALOG; PAY-01 stays count | — |
| Beneficiary / bank-name / wait_p95 / HTTP 5xx | **Done (derived)** | — |
| PAdES / PKI PDF signing | **Optional** when cert env is set | Production IGR cert |

## Stale documentation (cleared this sync)

| Former claim | Status |
|--------------|--------|
| PHASE_REPORT Phase 10: PDF/Excel not shipped | Updated |
| IMPLEMENTATION_STATE “Next: Phase N” | Removed; Next = none |
| TEST_PLAN missing e2e/05 / pack / seed-hold | Updated |
| SECURITY_MODEL audit “export CSV” only | Updated |
| README missing gap-loop / contracts / QA artifacts | Updated |
| QA_RESULTS pdf-dict / seed BLOCKED | Updated to hold/pass derived |
| DOC_VS_IMPL_GAP stale verdict | This rewrite |

## Release checklist still open

Production PAdES still needs a real IGR certificate in env (not committed). No other open release boxes in the original P1/P2/Wave C queue.
