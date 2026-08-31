# Implementation state

**Current phase:** Program complete — KPI Intelligence closeout + 10-phase drill/visual plan (P1–P10) shipped.  
**Date:** 2026-08-20  
**Constraint:** Catalog IDs were **not** mass-renamed. Dashboard `/api/executive/*` and domain APIs were **not** deleted. There is still **one** React page: `pages/MetricDetail.js` at `/metrics/:metricId`.

**Next:** None in the implementation queues (`GAP_LOOP_PLAN`, 10-phase canvas). Remaining holds are product/ops only (production PAdES cert; do not invent extra seed PII or unallocated v2 IDs).

---

## Phase 10 decisions (program closeout + drill/visual hardening)

1. **Same page** — Remaining experimental IDs (PEAK-01, SRO-REV / SRO-GROWTH / SRO-LOW) stay on `/metrics/:metricId`. Lineage is enabled for every family.
2. **Drill/visual P10** — Playwright proves REV-06 map/heatmap → URL; keyboard-selectable map districts; PDF export includes chart table mode (serialized geography, not a screenshot); workspace tiles carry in-hero sparks; Achievement × YoY league scatter on `/compare`; DQA field × district heatmap; NW-02 correlates_with RSK-04; SRO family reuses office RangeBar; CIT `session` documented as analogue only; unallocated pdf-dict-v2 IDs stay out of live visuals (PAY-06 allocated in EXTRA_CATALOG).
3. **Clickability** — Dashboard `KpiCard`s open metric URLs (audit in `CLICKABILITY_AUDIT.md`). Public CSAT and non-card strips stay governed.
4. **URL / export / narrative** — `compare_to` and extras round-trip in the URL. CSV / XLSX / native `%PDF` export include identity, FY, scope, filters, certification. Narrative uses authorised aggregates and is labelled generated vs official.
5. **Actions** — Family-specific advisory next steps; work-queue create; no automatic enforcement.
6. **Exceptions** — UI requests `limit=25` and pages with URL `offset`. API returns `total` for in-memory queues. Queue tables use CSS windowing (`data-table-window`).
7. **Dictionary** — Live catalog rows remain `pdf-dict-v1`; PAY-06 is signed EXTRA_CATALOG amount (PAY-01 stays count). Dashboard formulas were not rewritten to force reconcile.

## Validation

```bash
cd backend && python -m pytest test_metric_registry.py test_semantic_layer.py test_metric_service.py test_rev_reg.py test_ops.py test_risk_net.py test_cit_pay_asr.py test_sys_dqa.py test_pdf_dict_v2.py -q
python3 backend/scripts/export_kpi_semantic.py
cd frontend && CI=true yarn test --watchAll=false src/lib/metricQuery.test.js
cd frontend && yarn a11y
cd frontend && E2E_BASE_URL=http://127.0.0.1:13000 E2E_API_URL=http://127.0.0.1:18000 yarn e2e e2e/03-metric-path.spec.js
```

---

## Phase 9 decisions

1. **Same page** — CIT, PAY, ASR, SYS, DQA, and refund (PEN-07/08/09) use `/metrics/:metricId`. No `CitizenDetail.js` / `PayDetail.js` / `SystemDetail.js`.
2. **Citizen** — Funnel, **Sankey**, friction heatmap, conversion table, language split, grievance themes. Drill: state → district → journey → stage → channel → session (session is analogue via `cases` — no dedicated collection).
3. **Refund** — Stage funnel, amount waterfall, clarification loops, officer concentration (no beneficiary field in seed). PEN-07/08 overlays from `refund_cases`.
4. **Payment** — Recon waterfall, challan→bank→defacement funnel, online/office mix, paid-not-defaced queue. PAY-01 never overlaid from MIS ₹ Cr.
5. **ASR** — Scatter, price/confidence histograms, zone queue, `/asr/simulate` formula. PEER-03 stays certify.
6. **System** — Incident queue, connector scorecard, dependency map. SYS-01 availability stays certify 99.4. SYS-04/05 overlay from incidents when present.
7. **Data quality** — Field completeness Pareto, missing-field heatmap (field × district), DQA-07 from MIS, DQA-03/06 from connector counts (certify formulas).
8. **Lineage** — Metric → Formula → Dataset → Transform → Source system → Record (sample id masked for non-HQ).

## Validation

```bash
cd backend && python -m pytest test_metric_registry.py test_semantic_layer.py test_metric_service.py test_rev_reg.py test_ops.py test_risk_net.py test_cit_pay_asr.py test_sys_dqa.py -q
python3 backend/scripts/export_kpi_semantic.py
cd frontend && CI=true yarn test --watchAll=false src/lib/metricQuery.test.js
cd frontend && yarn a11y
```

---

## Phase 8 decisions

1. **Same page** — RSK-01…15 and NW-01…10 use `/metrics/:metricId`. Review queue, potential-exposure waterfall, score/confidence histograms, reason heatmap, entity graph, comparables, and explainability are registry-driven (`MetricRisk.js` panels), not `RiskDetail.js` / `FraudDetail.js`.
2. **Language** — UI copy uses *risk / indicator / lead / anomaly / requires review / potential exposure*. Catalog label RSK-06 remains `Confirmed Leakage`. Funnel last stage is “Confirmed cases (official status)”. No automatic allegation, penalty, or refusal.
3. **Scoped snapshot** — `overlay_from_cases` sets RSK-01/02/04/06 from scoped `risk_cases` (score field `risk_score`). It does **not** write Risk.js `screened` (1,250,000) onto RSK-01. RSK-03 is mean `districts.risk_index`. NW-01/02/07/08 overlay from `fraud_networks`; NW-03/05/06 keep catalog constants (dashboard aliases have semantic_gap).
4. **Facts overlay** — MIS `_aggregate` overlays RSK-12/13/14/15 only. Facts UV counts are not mixed onto RSK-01.
5. **Drill** — Risk: state → division → district → SRO → risk band → case. Network: state → district → network → entity → relationship → transaction → evidence. NW transaction grain is `network_transactions` projected from transacted edges (fallback: edges). No `/transactions/:id`. No invented amount/beneficiary fields. Party labels masked for non-HQ.
6. **Explainability** — Score, band, reason codes, rule hits, static feature weights (`risk-rules-v1.2`), comparables (same formula as `risk_case_detail`), model version, calculation time, confidence, human outcome. Not a live model payload.
7. **Human review** — `POST /api/metrics/{id}/review` records decision, reviewer, reason, timestamp, override reason, and case status. Creates a work-queue case. Updates `risk_cases.status` only on explicit human `cleared` / `confirmed` / `requires_review`. Audit `inspect` / `review` on sensitive resources.
8. **Evidence** — Network investigative pack surfaces parties, properties, witnesses, intermediaries, transacted documents, shared identifiers, and relationship history from the graph. Payments/addresses are empty when not in the mart.
9. **Reconcile** — Documented in `risk_net.RECONCILE_NOTES`. Risk/Fraud dashboard formulas unchanged (including hardcoded screened and certify `score` vs `risk_score`).

## Validation

```bash
cd backend && python -m pytest test_metric_registry.py test_semantic_layer.py test_metric_service.py test_rev_reg.py test_ops.py test_risk_net.py -q
python3 backend/scripts/export_kpi_semantic.py
cd frontend && CI=true yarn test --watchAll=false src/lib/metricQuery.test.js
cd frontend && yarn a11y
```

---

## Phase 7 decisions

1. **Same page** — SRV-01…11, PEN-01…10, CAP-01…09 use `/metrics/:metricId`. Operational panels (ageing, P50–P90 range, slot/counter heatmaps, breach queue, demand vs capacity, simulation) are registry-driven, not per-KPI files.
2. **Scoped snapshot** — `scale_ops_snap` recomputes PEN-01/02/03/05/06 from scoped `districts.pendency` (Command Centre grain). It does **not** replace PEN-01 with `sum(sros.backlog)`. SRV-04/05 and CAP-02 overlay the Office SRO formulas when the office mart is present (documented vs certify constants).
3. **Facts overlay** — SRV-06, SRV-11, CAP-09, REG-15 from MIS `_aggregate` only. PEN-01 and SRO wait/util are not overlaid from facts.
4. **Drill** — State → Division → District → SRO → Service type / age bucket / slot → Case. PEN-07/08 keep refund stage. URL filters preserved.
5. **Preventive SLA** — PEN-05 and family exceptions show case, stage, age, remaining SLA, age-based breach **band** (not a model score), bottleneck, owner, recommended next action. Human review required; no automatic legal action.
6. **Simulation** — `POST /api/metrics/{id}/simulate` reuses `office_simulate` (`wait *= staff/new_staff * (1 - 0.05 * counters)`). Extended hours map to that counter factor. Appointment redistribution is equal-share descriptive. UI labels simulation vs observed.
7. **Reconcile** — Office `avg_wait_min` / `capacity_utilisation` / `backlog` vs catalog SRV-04 / CAP-02 / PEN-01 stay documented in `ops.RECONCILE_NOTES`. Dashboard formulas unchanged.

## Validation

```bash
cd backend && .venv/bin/python -m pytest test_metric_registry.py test_semantic_layer.py test_metric_service.py test_rev_reg.py test_ops.py -q
python3 backend/scripts/export_kpi_semantic.py
cd frontend && CI=true yarn test --watchAll=false src/lib/metricQuery.test.js
cd frontend && yarn a11y && yarn build
```


---

## Phase 6 decisions

1. **Same page** — REV-01…13 and REG-01…18 use `/metrics/:metricId`. New panels are registry-driven (`waterfall`, `mix`, `heatmap`, `funnel`, `evidence`), not per-KPI files.
2. **Scoped snapshot** — `scale_snap` applies geo share to additive IDs and recomputes REV-08 / REV-09 from scoped districts. REG-11…18 overlay MIS `_aggregate` when `registration_facts` exist; REG-01 is not overlaid.
3. **Descriptive drivers only** — instrument mix, urban/rural, refund, volume, working-day, seasonality are labelled `attribution: "descriptive"`. Property-use mix is omitted unless facts are present (`PROPERTY_SHARE = None`).
4. **Target / forecast** — series layers: actual, target, prior (REV-07 ratio 1/1.05), cumulative, run-rate forecast (`REV-10`) and a ±10% band. Compare modes: prior, YoY, vs target, vs forecast, vs Maharashtra, peer district (`compare_to`).
5. **Geo drill** — Maharashtra → division → district → SRO → instrument → transaction. URL filters are preserved. Evidence is a masked transaction ledger (consideration bands for non-HQ).
6. **Reconcile** — Command Centre `net_revenue_cr` is `round(sum(revenue_cr), 0)`; metric REV-06 keeps 2 decimals. REG-01 (districts) vs REG-11 (facts completed count) remain distinct grains. Documented in `rev_reg.RECONCILE_NOTES`.

## Validation

```bash
cd backend && .venv/bin/python -m pytest test_metric_registry.py test_semantic_layer.py test_metric_service.py test_rev_reg.py -q
python3 backend/scripts/export_kpi_semantic.py
cd frontend && CI=true yarn test --watchAll=false src/lib/metricQuery.test.js
cd frontend && yarn a11y && yarn build
```


---

## Phase 5 decisions

1. **One page** — `/metrics/:metricId` resolves canonical IDs, legacy aliases (banner), unknown (404), and unauthorized (403). No per-KPI page files.
2. **Registry-driven chrome** — `page_modules` + `visuals[]` decide which panels render. Filters come from `metric.filters.supported`.
3. **URL is analytical context** — `fy`, `district`, `sro`, and metric dimensions sync via query string (`/metrics/REV-06?fy=2025-26&district=Pune&sro=Haveli-1`).
4. **KPI cards** — primary click navigates to the metric page; inspect opens `DrillInspector`; ⋯ menu has Explain / Compare / Export / Assign (Alert and Report stay disabled).
5. **Drill** — `isDrillPath` covers Command Centre, executive workspaces, `/metrics/*`, and domain dashboards (forecast, risk, fraud, office, refund, citizen, ASR).
6. **Pilots** — REV-06 (financial), PEN-01 (operational), RSK-01 (risk) exercise distinct filter packs and panels on the same shell.

## Validation

```bash
cd frontend && CI=true yarn test --watchAll=false src/lib/metricQuery.test.js
cd frontend && yarn a11y && yarn build
```


---

## Phase 4 decisions

1. **One engine** — `backend/metric_service.py` `MetricService`. Routers in `metric_intel.py` are thin.
2. **Same URLs** — `/api/metrics` and `/api/metrics/{id}/…` unchanged. No second generic API.
3. **Filters** — `parse_metric_query` rejects unknown dimensions (`week`, `channel` on SYS-01, date range > 366 days).
4. **Scope** — JDR/SRO cannot read another district via query string (`unauthorized_scope` 403). Statewide default is **clamped** to their jurisdiction so MetricDetail still works.
5. **Calculations** — still `compute_kpi_snapshot` + analytics helpers. No new formulas.
6. **Indexes** — `ensure_metric_indexes()` on startup for districts, sros, risk_cases, refund_cases, fraud_networks, network_transactions, cases.
7. **Exceptions** — paginated (`limit` default 25, max 100) and Mongo-filtered by RBAC.
8. **Errors** — `unknown_metric` 404, `invalid_filter` 400, `unauthorized` / `unauthorized_scope` 403, `calculation_failure` 500. Aliases stay 200 with `deprecated_alias`.
9. **Audit** — evidence, exceptions (case/network), alias view, summary, export.

## Validation

```bash
cd backend && python -m pytest test_metric_registry.py test_semantic_layer.py test_metric_service.py -q
```


---

## Phase 3 decisions

1. **Dimensions** = only keys backed by marts (`backend/semantic/dimensions.py`). Week/language/device/cohort were excluded.
2. **Filters** are metric-aware (`filters_for`): supported / default / required / hidden / RBAC scope.
3. **Visuals** reuse existing components (kpi, area, line, bar, choropleth, table, network, funnel, pareto, scatter, histogram).
4. **Drill** is family-based with refund/ASR/fraud overrides. Named entities (`transaction`, `case`, `network`) are not filter dimensions.
5. **Related graph** uses catalog IDs only (`driver_of`, `derived_from`, `correlates_with`, `parent_of`, `child_of`, leading/lagging).
6. **API shapes** are Pydantic contracts in `backend/semantic/contracts.py`; `/api/metrics/*` validates on the way out. `summary.value` is kept for the existing MetricHero.
7. **Format tokens** are shared: `backend/semantic/format_engine.py` and `frontend/src/lib/format.js`.
8. **Status** is On Track / Watch / At Risk / Critical / Not Applicable / Insufficient Data — not per-card red/green.

## Governed files

| File | Role |
|------|------|
| `backend/semantic/` | Dimensions, filters, visuals, drill, relations, format, status, contracts |
| `backend/config/kpi_semantic.json` | Machine-readable semantic pack (generated) |
| `docs/kpi-intelligence/FILTER_DIMENSION_REGISTRY.md` | Dimension + filter packs |
| `docs/kpi-intelligence/KPI_VISUAL_REGISTRY.md` | Visual types + family templates |
| `docs/kpi-intelligence/KPI_DRILL_REGISTRY.md` | Drill paths + related graph |
| `backend/metric_registry.py` | `attach_semantic()` on `get_governed_metric` |
| `backend/metric_intel.py` | Existing generic APIs; contract-validated responses |
| `backend/test_semantic_layer.py` | Semantic validation |

## Validation

```bash
cd backend && python -m pytest test_metric_registry.py test_semantic_layer.py -q
python3 backend/scripts/export_kpi_semantic.py
```

## Overlay APIs

`GET /api/metrics*` is implemented once, via MetricService. Dashboard domain APIs remain.

---

## Phase 2 decisions

1. **Canonical IDs** = `backend/metrics.py` `METRIC_CATALOG` keys (`pdf-dict-v1`).
2. **MIS-only IDs** = `EXTRA_CATALOG` (`PEAK-01`, `SRO-REV`, `SRO-GROWTH`, `SRO-LOW`), experimental.
3. **Same ID / different meaning** is recorded in `COLLISIONS` — never silently merged. Catalog formula wins; MIS titles/units that disagree stay documented.
4. **Dashboard field names** resolve through `FIELD_ALIASES` → `ALIASES`. Bindings with a different formula are `semantic_gap: true`.
5. **New IDs** (refund amount, SRO count, ASR revise-up, …) wait for signed `pdf-dict-v2`.
6. **Families:** REV, REG, SRV, PEN, CAP, RSK, PAY, CIT, SYS, DQA, NW, plus ASR (ZONE/PEER/AREA), PEAK, SRO. Refund stays PEN with module `refund`.

## Governed files

| File | Role |
|------|------|
| `backend/metrics.py` | PDF dictionary |
| `backend/metric_registry.py` | Runtime registry + alias resolve |
| `backend/config/kpi_governance.py` | Families, collisions, field aliases, allowed vocab |
| `backend/config/kpi_crosswalk.json` | Structured crosswalk (generated) |
| `backend/metric_validate.py` | Validation used by tests/CI |
| `backend/scripts/export_kpi_governance.py` | Regenerates JSON + markdown |
| `.github/workflows/kpi-registry.yml` | CI for registry tests |

## Registry schema

`get_governed_metric()` now returns the full governed record (id, aliases, name, formula, numerator/denominator, domain, family, module, dimensions, drill, lineage, owners, version, related, permissions, active/experimental/deprecated).

## Validation

`python -m pytest backend/test_metric_registry.py` (requires `pytest-xdist` in `requirements.txt`). Checks unique IDs, alias cycles, units, domains, related refs, dashboard inventory resolve, MIS resolve, frontend field aliases, crosswalk JSON coverage.

## Counts

- Canonical metrics: **119**
- Field aliases: **59**
- Documented collisions / semantic gaps: **16**
- Dashboard inventory cards: **211** (all IDs resolve)

## Overlay APIs (Phase 3 APIs — already present)

Do **not** add a second generic KPI API. `backend/metric_intel.py` already implements list/definition/summary/series/breakdown/geo/distribution/drivers/exceptions/evidence/lineage/related/compare/narrative/actions/export. Alias requests are audit-logged.
