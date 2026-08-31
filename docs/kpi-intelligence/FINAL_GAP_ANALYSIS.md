# Final gap analysis

Comparison of the delivered KPI Intelligence platform against the original program objective: one metadata-driven `/metrics/:metricId` page, governed registry, no silent ID rename, existing dashboards preserved.

## What is done

- Canonical registry (`pdf-dict-v1`, 119+ IDs) with aliases and collision records.
- Semantic layer (filters, drill, visuals, relations) generated into `kpi_semantic.json`.
- Metric API under `/api/metrics/{id}/…` (summary, series, geo, breakdown, drivers, exceptions, evidence, lineage, compare, narrative, actions, review, simulate, export).
- Generic React page only — no per-KPI `*Detail.js`.
- Dashboard KpiCards: **55/55 clickable** to a metric URL (see CLICKABILITY_AUDIT.md). Semantic-gap nearest-IDs stay documented in KPI_CROSSWALK.md.
- URL state: `fy`, geo, division/district/SRO, article, compare_to, and family extras.
- Family deep-dives: REV/REG, SRV/PEN/CAP, RSK/NW, CIT/PAY/ASR, SYS/DQA, refund via PEN-07/08/09.
- RBAC: JWT + module perms + geo clamp; non-HQ masking on risk/network evidence; export requires `export`.
- Audit: view/export/copilot/review/inspect/simulate events where wired.
- AI narrative: scoped aggregates + official formula; labelled generated vs official; live Mistral rewrite on `POST /api/metrics/{id}/narrative` when `MISTRAL_API_KEY` is set (template fallback otherwise); `/api/copilot/chat` uses the same helper.
- Metric export: CSV + XLSX + native PDF pack on the generic metric page (`export` perm, audited).
- Recommended actions: family-specific advisory copy; work-queue case create; no automatic enforcement.
- Tests: registry, semantic, service, family helpers, clickability, URL filters; frontend metricQuery + a11y-smoke; production build.

## Remaining items

### P0 blocker

None identified for the sandbox/demo deployment path (`docker compose` + certify fixtures).

### P1 before production

| Item | Notes |
|------|--------|
| Native PDF / Excel / management-pack export | **Done.** Same filters as CSV: `export.xlsx` (OOXML) and `export.pdf` (native PDF binary). Identity, FY, scope, timestamp, filters, certification notes; `export` perm + audit. No second React page. PAdES signing is not provisioned. |
| Live Copilot on the metric page | **Done.** `/narrative` uses scoped aggregates. When `MISTRAL_API_KEY` is set, optional live rewrite (`live: true`, labelled generated). Template fallback unchanged without key or on API error. |
| Browser E2E against a running UI | **Done (path + case/evidence).** Playwright: `01` screenshots, `02` DIG/SRO masking, `03` Command Centre → REV-06 → district → SRO → Back, `04` JWT geo, `05` Risk → RSK-04 → district → SRO → case → evidence → Back. CI `yarn e2e` in `viz-standards.yml`. No Cypress. |
| Role-matrix live test | **Done.** JWT smoke: HQ other-district 200; DIG other-division 403; JDR/SRO other-district 403 (`unauthorized_scope`). Playwright `e2e/04-rbac-jwt.spec.js` + masking `02-role-matrix.spec.js`. |
| Certify `score` vs `risk_score` | **Done (dual-read).** Control total still `count(score>=80)` with fallback 40. `GET /api/certify/status` returns `rsk04_field_mapping` with seed `risk_score>=80` count. Metric pages overlay `risk_score`. Do not rewrite certify onto the seed field. |
| PAY-01 catalog count vs MIS ₹ Cr | **Verified.** Catalog `Count(challans)` / unit `count`. Metric overlay `pay_count_from_facts` (live HQ summary 5,543). MIS `_cr(challan)` is not written onto PAY-01 (`facts_pay_from_aggregate` skips it). CROSSWALK `governed_conflict`, `do_not_rename`. |

### P2 enhancement

| Item | Notes |
|------|--------|
| Exception list offset UI | **Done.** UI Prev/Next (`metric-exceptions-pager`) reads `limit`/`offset` from the URL. API `count` is page size; `total` is the full queue length for in-memory families. Histogram/score bands are the current page. |
| Table virtualization | **Done (CSS window + library deferral).** Queues use `DataTable windowed` (`max-h-80`, sticky header). Row virtualizers not added: P2-PAGER already caps the DOM at `limit=25`. |
| True Sankey / service-map graph | **Done.** CIT conversion is `Sankey` (`metric-journey-sankey`) from consecutive funnel counts. SYS dependency map remains `NodeLink`. No invented drop-off series. |
| Beneficiary / bank-name / P95 / 5xx series | **Done (derived).** Substitutes from existing marts; not invented PII. See `SEED_FIELD_HOLD.md`. Certify `seed_field_hold.derived`. |
| PEER-03 / CIT-06 / NW-03/05/06 overlays | **Done.** Metric overlays call `retain_overlay_hold_ids`. Certify constants stay 14.0 / 0.68 / 24 / 7 / 3. Dashboard aliases remain `semantic_gap` in CROSSWALK (no silent merge). |
| Workspace KPI tiles beyond the 55 KpiCards | **Done.** 114 certify workspace tiles + 36 MIS tiles link by catalog ID (`WORKSPACE_TILE_AUDIT.md`). 11 collision IDs kept (PAY-01, REV-07, …). No mass rename. |

### Future roadmap

- Signed `pdf-dict-v2` for remaining distinct IDs where catalog and MIS disagree (REV-07 title, etc.). **Blocked unsigned** as a full dictionary cutover. Proposal in `PDF_DICT_V2_PROPOSAL.md`. Live catalog remains `pdf-dict-v1`; **PAY-06** amount is allocated in `EXTRA_CATALOG` (PAY-01 stays count).
- Dedicated transaction collection for network drill. **Done.** `network_transactions` is projected from transacted edges; empty collection falls back to edges. Amount/beneficiary/deed are not invented.
- Playwright suite (no Cypress): screenshots, DIG/SRO masking, Command Centre path, JWT geo, and Risk → RSK-04 → district → SRO → case → evidence → Back (`e2e/05-metric-case-evidence.spec.js`).
- Signed report-service PDF binary. **Done (unsigned binary).** `export.pdf` is a native `%PDF` from the report service. PAdES/PKI signing is not implemented and is not faked. XLSX remains native OOXML. Letterhead HTML remains the office scorecard print path.

## Program definition of done — status

| Criterion | Status |
|-----------|--------|
| Canonical metric registry implemented | Met |
| Metric conflicts governed | Met (documented, not silently merged) |
| Legacy mappings work | Met (`net_revenue_cr` → REV-06) |
| Metric API exists | Met |
| `/metrics/:metricId` works | Met |
| All governed dashboard metrics link correctly | Met for KpiCards (55/55); workspace + MIS tiles (150) keep catalog IDs (`WORKSPACE_TILE_AUDIT.md`); public CSAT documented non-clickable |
| Metric-aware filters work | Met |
| URL state works | Met for fy/geo/compare/extras |
| Trends / targets / variance / comparison | Met where catalog supports them |
| Geo / drivers / exceptions / evidence / lineage / related | Met per family modules |
| AI narrative respects scope | Met (RBAC parse + authorised districts only; live rewrite does not change official value/formula) |
| RBAC verified | Met in unit/scope tests; live JWT geo 403 matrix + DIG/SRO chart-masking Playwright |
| Audit behavior verified | Met for export/narrative/review/inspect |
| Export respects filters | Met for CSV / XLSX / native PDF geo overlay |
| Existing dashboards still work | Domain pages unchanged; build/a11y pass |
| Frontend build passes | Met (pre-existing eslint warnings) |
| Backend tests pass | Met |
| Documentation complete | Met for the listed kpi-intelligence set |
| Final gap analysis complete | This file |
