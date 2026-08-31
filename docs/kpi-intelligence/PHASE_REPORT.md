# KPI Intelligence phase reports

## Phase 10 of 10 — Closeout

**Date:** 2026-08-20  
**Result:** Production-hardening on the generic page plus drill/visual P10 closeout. Clickability audit (55/55), URL state, scoped narrative, advisory actions, CSV/XLSX/native PDF export, exception pager, lineage, DEVELOPER_GUIDE + FINAL_GAP_ANALYSIS. Drill/visual: map/heatmap → URL (Playwright), keyboard map, PDF chart table mode, workspace tile sparks, Achievement × YoY scatter, DQA field×district heatmap, NW-02↔RSK-04, SRO RangeBar. Live catalog remains `pdf-dict-v1`; PAY-06 allocated in EXTRA_CATALOG only. No per-KPI React pages.

### Hardening notes

- PDF/Excel shipped (`export.xlsx` + native `%PDF`; PAdES when cert provisioned). Live DIG/SRO browser matrix covered by `e2e/04-rbac-jwt.spec.js`.
- Copilot live model remains `/api/copilot/chat` when keyed; metric narrative is the scoped fallback.
- Existing domain dashboards were not rewritten.

---

## Phase 9 of 10 — Remaining domain intelligence

**Date:** 2026-08-18  
**Result:** CIT, refund (PEN-07/08/09), PAY, ASR, SYS, and DQA on the generic metric page, plus lineage chain Metric → Formula → Dataset → Transform → Source → Record.

### Exit criteria

| Criterion | Status |
|-----------|--------|
| CIT pages complete | Done — funnel, conversion, friction, language, grievances |
| Refund pages complete | Done — amount waterfall, clarification loops, officer concentration |
| PAY pages complete | Done — recon waterfall, payment chain, paid-not-defaced queue |
| ASR pages complete | Done — scatter, histograms, simulate |
| SYS pages complete | Done — incidents, connectors, dependencies; SYS-01 stays certify |
| DQA pages complete | Done — missing-field heatmap, DQA-07 overlay |
| Domain drill works | CIT + channel; PAY + defaceStatus; SYS + system; DQA + qualityDimension |
| Lineage integrated | Chain + sample record (masked for non-HQ) |
| Existing dashboard totals reconcile | Documented; formulas unchanged |
| Tests pass | 81 backend + 16 frontend |

### What was not done

- Did not overlay CIT-06 from Citizen.js effort_index (semantic_gap).
- Did not overlay PEER-03 (no valid_peer_groups field).
- Did not invent beneficiary or bank-name fields.
- Did not create per-KPI pages.

---

**Date:** 2026-08-18  
**Result:** CIT, PAY, and ASR (ZONE/PEER/AREA) deep-dive on the single `/metrics/:metricId` page: journey funnel, friction heatmap, grievance themes, challan/deface/bank waterfall, market-vs-ASR scatter, zone queue, and ASR simulation. Dashboard Citizen.js / Asr.js formulas unchanged.

### Exit criteria

| Criterion | Status |
|-----------|--------|
| Citizen metric pages complete | Done — CIT-01…08 on generic page |
| Payment metric pages complete | Done — PAY-01…05; PAY-01 never overlaid from MIS ₹ Cr |
| ASR metric pages complete | Done — ZONE-02 / PEER-03 / AREA-04 + scatter + simulate |
| Journey funnel / friction works | Done — statewide journey mart on drivers |
| Tests pass | `test_cit_pay_asr.py` + prior suites |

### What was not done

- Did not overlay CIT-06 from Citizen.js effort_index (semantic_gap).
- Did not overlay PEER-03 (no valid_peer_groups field).
- Did not create per-KPI pages.

---

## Phase 8 of 10 — Risk and Network

**Date:** 2026-08-18  
**Result:** RSK and NW deep-dive on the single `/metrics/:metricId` page. Gap-fill vs the official brief: indicator language, comparables, confidence/false-positive/recovery trends, network drill through transaction, investigative evidence pack, human review capture, and inspect/review audit. Model output is not legal action.

### Exit criteria

| Criterion | Status |
|-----------|--------|
| Risk metric pages complete | Done — RSK-01…15 on generic page + risk panels |
| Network metric pages complete | Done — NW-01…10 including graph, centrality, clusters, cycles |
| Risk reason analysis works | Done — Pareto + district × reason heatmap |
| Explainability works | Done — score, band, rule hits, weights, comps, version, time, confidence, human outcome |
| Network graph integrated | Done — existing NetworkGraph on drivers payload |
| Network drill works | Done — state → district → network → entity → relationship → transaction → evidence |
| Evidence access governed | Done — HQ vs non-HQ mask; payments/addresses empty when not in mart |
| Human decision workflow preserved | Done — POST `/api/metrics/{id}/review` (no automatic allegation) |
| Sensitive data RBAC verified | Done — assignee/party mask + inspect audit |
| Tests pass | `test_risk_net.py` + prior suites |

### What was not done

- Did not overlay the hardcoded 1,250,000 screened volume onto RSK-01.
- Did not change certify’s `score>=80` query (seed field is `risk_score`); metric pages overlay `risk_score`.
- RSK-09 stays the certify constant (no `review_cycle_days` field).
- NW-03 / NW-05 / NW-06 dashboard aliases keep semantic_gap; not overlaid from party counts or cycle flags.
- No automatic demand notice, recovery, or prosecution.

---

## Phase 7 of 10 — Service, Pendency, and Capacity

**Date:** 2026-08-18  
**Result:** Operational intelligence for SRV, PEN, and CAP on the single `/metrics/:metricId` page: P50/P90, ageing, slot/counter heatmaps, SLA breach queue, office peer range, demand vs capacity, and labelled staffing simulation.

### Exit criteria

| Criterion | Status |
|-----------|--------|
| Service metric pages complete | Done — SRV-01…11 on generic page + ops panels |
| Pendency metric pages complete | Done — PEN-01…10 including ageing and SLA countdown queue |
| Capacity metric pages complete | Done — CAP-01…09 including demand/capacity and peer range |
| SLA breach queue works | Done — exceptions + preventive queue (human review) |
| Ageing analysis works | Done — catalog PEN-01/02/03 split; facts overlay when present |
| Office peer comparison works | Done — `compare_to` district/SRO + P50–P90 range |
| Operational drill works | Done — state → division → district → SRO → service/stage |
| Case drill works | Done — queue / evidence timeline; refund stage for PEN-07/08 |
| Existing values reconcile | Documented; Command Centre / Office formulas unchanged |
| Tests pass | `test_ops.py` + prior suites |

### What was not done

- No dedicated hour-of-day grain (slots are 10:00–13:00 / 13:00–16:00 / 16:00–18:00; heatmap is weekday × slot).
- Breach probability is an age band, not a trained model score.
- Simulation does not auto-apply staffing or hours; human review required.
- Productive FTE / staff availability have no catalog IDs — CAP-03/CAP-02 from existing marts only.

---

## Phase 6 of 10 — Revenue and Registration domain

**Date:** 2026-08-18  
**Result:** All canonical REV and REG metrics deep-dive on the single `/metrics/:metricId` page: waterfall, mix, heatmap, funnel, decomposition, target/forecast, geo + instrument + transaction drill, masked ledger, peer/state/target/forecast comparison.

### Exit criteria

| Criterion | Status |
|-----------|--------|
| All canonical REV metrics route | Done — REV-01…13 via registry + `test_rev_reg` |
| All canonical REG metrics route | Done — REG-01…18 via registry + `test_rev_reg` |
| Dashboard cards link correctly | Unchanged — `KpiCard` `href={metricHref(id)}` |
| Revenue decomposition works | Done — `decompose_change` descriptive factors |
| Revenue target/forecast works | Done — series layers + compare `vs_target` / `vs_forecast` |
| Registration dimensional analysis | Done — instrument treemap, urban/rural, facts property-use, funnel |
| Geo drill works | Done — state → division → district → SRO → article → transaction |
| Transaction drill works where allowed | Done — evidence ledger; consideration bands for non-HQ |
| Comparison works | Done — prior, YoY, peer, vs Maharashtra, target, forecast |
| Existing dashboard values reconcile | Documented rounding/grain notes; dashboard formulas unchanged |
| Tests pass | `test_rev_reg.py` + prior suites |

### What was not done

- No fabricated property-use shares on the district snapshot.
- Decomposition is descriptive contribution, not a causal or model-based attribution.
- REG-11…18 remain empty (Insufficient Data) when `registration_facts` is absent.

---

## Phase 5 of 10 — frontend metric intelligence framework

**Date:** 2026-08-18  
**Result:** One reusable `MetricDetail` shell at `/metrics/:metricId`. Dashboard KPI cards open that route. Drill inspector works on executive and domain dashboards. No per-metric page files.

### Exit criteria

| Criterion | Status |
|-----------|--------|
| `/metrics/:metricId` exists | Done — `App.js` + `pages/MetricDetail.js` |
| Generic page framework works | Done — header, filters, hero, panels from `page_modules` |
| Metric-aware filters work | Done — `MetricFilters` + `filters.supported` |
| URL filter state works | Done — `metricQuery.js` read/write + geoLevel/geoKey |
| Hero works | Done — applicable fields only |
| Trend works | Done — area/line via `MetricChart` |
| Breakdown works | Done — table + geo drill into URL |
| Dashboard click opens page | Done — `KpiCard` primary click → `href` |
| Drill context remains functional | Done — inspect control + `isDrillPath` |
| REV / PEN / RSK pilots | Done — same page, distinct packs |
| Frontend build passes | See validation commands |

### What was not done

- Set Alert / Add to Report remain disabled (later phase).
- No Playwright browser suite; unit tests + a11y-smoke cover the contract.
- Payment / System / Data Quality still live under executive workspaces (no extra domain routes).

---

## Phase 4 of 10 — generic backend analytics engine

**Date:** 2026-08-18  
**Result:** One `MetricService` powers all `/api/metrics` routes. Dashboard APIs were not deleted. Calculations still come from `compute_kpi_snapshot` and analytics helpers.

### Exit criteria

| Criterion | Status |
|-----------|--------|
| Generic metric service exists | Done — `backend/metric_service.py` |
| Core generic APIs work | Done — same `/api/metrics` paths, thin router |
| Aliases resolve | Done — 200 + `deprecated_alias` / `alias_of` |
| Filter validation works | Done — `metric_query.parse_metric_query` |
| Authorization scope works | Done — clamp + `unauthorized_scope` 403 |
| Summary / series / breakdown / compare | Done — service builders + tests |
| Error handling standardized | Done — `metric_errors.py` codes |
| API tests pass | Done — `test_metric_service.py` (30 total with prior suites) |

### What was not done

- Dashboard `/api/executive`, `/api/risk`, … still have their own handlers (intentionally).
- No Redis cache for aggregations (definitions are process-cached; aggregations stay live).
- MetricDetail UI wiring is Phase 5.

---

## Phase 3 of 10 — semantic layer and analytical contracts

**Date:** 2026-08-18  
**Result:** The Phase 2 registry is now executable: dimensions, metric filters, visuals, drill, related graph, Pydantic response contracts, unit format engine, governed status engine.

### Exit criteria

| Criterion | Status |
|-----------|--------|
| Dimension registry complete | Done — `FILTER_DIMENSION_REGISTRY.md` + `semantic/dimensions.py` (project-backed only) |
| Metric-aware filters defined | Done — family packs + REV-06 / RSK-01 / refund overrides |
| Visual registry created | Done — `KPI_VISUAL_REGISTRY.md` + `kpi_semantic.json` |
| Drill registry created | Done — `KPI_DRILL_REGISTRY.md` |
| Related metric relationships defined | Done — `semantic/relations.py` |
| API response contracts defined | Done — Pydantic models; `/api/metrics/*` validates outbound |
| Unit formatting standardized | Done — format_engine + `frontend/src/lib/format.js` |
| Status engine governed | Done — On Track / Watch / At Risk / Critical / N/A / Insufficient Data |
| Semantic-layer validation passes | Done — `test_semantic_layer.py` |

### What was not done

- No second `/api/metrics` surface.
- No per-KPI React pages.
- Dashboard KpiCard colours were not mass-changed.
- Visual types without components/data (Sankey, boxplot, waterfall, choropleth-beyond-district) were not added.

Regenerate: `python3 backend/scripts/export_kpi_semantic.py`

---

## Phase 2 of 10 — KPI governance and normalization

**Date:** 2026-08-18  
**Result:** One governed registry. Catalog IDs not mass-renamed. Collisions explicit.

### Exit criteria

| Criterion | Status |
|-----------|--------|
| One canonical metric registry | Done — `get_governed_metric` + catalog + extras |
| Every discovered metric mapped | Done — 119 canonical IDs; 59 field aliases |
| Duplicate/conflicting IDs identified | Done — 16 collision / semantic-gap records |
| Conflicts resolved or explicitly governed | Done — catalog meaning retained; no silent merge |
| Alias system exists | Done — `resolve_metric_id` + audit on alias view |
| Registry validation passes | Done — 13 pytest cases + CI workflow |
| KPI crosswalk exists | Done — `KPI_CROSSWALK.md` + `backend/config/kpi_crosswalk.json` |
| KPI data dictionary exists | Done — `KPI_DATA_DICTIONARY.md` |
| Migration plan exists | Done — `MIGRATION_PLAN.md` |
| Dashboard inventory resolves | Done — all inventory `metric_id`s known |

### What was not done

- No `pdf-dict-v2` new IDs for amount vs count (PEN-07, PAY-01 unit split, CAP-07 office count).
- No mass UI.
- No mass rename of `METRIC_CATALOG` keys.

Regenerate docs: `python3 backend/scripts/export_kpi_governance.py`

---

# Phase 1 report — repository audit


**Program:** MAHA-NONDANI KPI Intelligence  
**Phase:** 1 of 10 — discovery, mapping, documentation, baseline  
**Date:** 2026-08-18  
**Code changes in this phase:** inventory generator + this documentation. **No metric ID rename. No new KPI pages.**

---

## Exit criteria

| Criterion | Status |
|-----------|--------|
| Full repository structure mapped | Done — `IMPLEMENTATION_STATE.md` §1 |
| All metric-definition sources identified | Done — §2 below |
| All KPI cards inventoried | Done — `dashboard_metric_inventory.json` (211 cards, 116 unique IDs) |
| Relevant APIs inventoried | Done — §6 |
| Routing documented | Done — §4 |
| DrillContext behavior documented | Done — §5 |
| Existing test/build baseline captured | Done — §7 |
| Architecture documentation created | Done — README + IMPLEMENTATION_STATE + this report |
| `dashboard_metric_inventory.json` created | Done |
| No important metric source unidentified | Done — catalog, certify snapshot, MIS, analytics fields, overlays, UI maps, memory docs |

Phase 2 (ID governance / aliases) may start. **Do not normalize catalog keys until Phase 2 rules are applied.**

---

## 1. Repository structure (top level)

```
maha-nondani-ai/
  backend/          FastAPI app, seed, metrics, routers, fixtures, pytest.ini
  frontend/         CRA/craco React app, src/pages, src/components, src/lib
  docs/kpi-intelligence/   this program
  memory/           PRD, roadmap, UAT, PDF acceptance
  docker-compose.yml + override
  .github/workflows/a11y.yml
```

Routers mounted from `backend/server.py`: auth, analytics, copilot, audit, cases, exports, notifications, ingest, platform, wave, admin, pending, gov, mods, certify, phase-b, mis, metric_intel.

---

## 2. Metric-definition sources (complete)

Searched the repo for METRIC_CATALOG, KPI, metric(s), MIS, scorecard, dashboard, target, variance, revenue, registration, refund, risk, citizen, office, capacity, system, data quality, network, fraud, ASR, pendency, service, payment.

**Executable definitions**

1. `backend/metrics.py` — labels/formulas/owners (`METRIC_CATALOG`).
2. `backend/certify.py` `compute_kpi_snapshot` — **actual numbers** used for certify + workspace tiles + metric-intel summary.
3. `backend/mis.py` `KPI_ITEMS` + computation over `registration_facts`.
4. `backend/analytics.py` — Command Centre + eight module overviews (field-named KPIs; some hardcoded e.g. risk `screened: 1250000`).
5. `backend/metric_registry.py` — aliases / extras (overlay).
6. `backend/metric_intel.py` — composers (not a second dictionary).
7. `frontend/src/lib/drillLinks.js`, `metricLinks.js` — display bindings.

**Non-executable:** `memory/PRD.md`, `PDF_ACCEPTANCE.md`, `ROADMAP_500.md`.

Nothing else defines catalog IDs. `ingest.py` only republishes the catalog.

---

## 3. Dashboard KPI inventory

Generated by `backend/scripts/build_dashboard_metric_inventory.py`.

| Host | Route | Visual | Count (approx) |
|------|-------|--------|----------------|
| Executive | `/` | KpiCard × 8 | 8 |
| Forecast … ASR | `/forecast` … `/asr` | KpiCard × 4–8 | 52 |
| ExecutiveWorkspaces | `/executive/workspaces/:id` | KpiCard from certify tiles | ~110 |
| MisRegister | `/?tab=mis` | table values | 32+ |
| PublicPortal | `/public` | CSAT panel, **not** KpiCard, unwired | 1 |

Each JSON object has: `page`, `component`, `display_title`, `metric_id`, `api_data_source`, `click_behavior`, `visual`, `filter_context`, `drill_behavior`.

**Click today:** most cards `href` → `/metrics/{id}`. Executive/workspaces also `onExplain` → toggle `DrillContext.metricId` (required by a11y-smoke).

---

## 4. Route map

### Public / auth

| Path | Page | Class |
|------|------|-------|
| `/login` | Login | auth |
| `/public` | PublicPortal | public transparency |

### Executive

| Path | Page | Class |
|------|------|-------|
| `/` | Executive | executive (Command Centre; tabs include MIS) |
| `/executive/workspaces/:workspaceId` | ExecutiveWorkspaces | executive domain (workspaces 1–15) |

### Domain dashboards

| Path | Page | Class |
|------|------|-------|
| `/forecast` | Forecast | domain |
| `/risk` | Risk | domain + case list |
| `/fraud` | Fraud | domain + network |
| `/office` | Office | domain + SRO |
| `/refund` | Refund | domain + case list |
| `/citizen` | Citizen | domain |
| `/asr` | ASR | domain + zones |

### Metric

| Path | Page | Class |
|------|------|-------|
| `/metrics/:metricId` | MetricDetail | **metric intelligence** (query: fy, geo, slices) |

There is **no** `/metrics` index route. Unknown IDs 404 from API; UI shows empty/error.

### Work / entity / admin

| Path | Page | Class |
|------|------|-------|
| `/work` | WorkQueue | cases |
| `/profile` | Profile | entity (user) |
| `/admin` | Admin | admin |
| `/admin/data` | AdminData | admin / ingest |
| `/labs` | PendingLabs | labs |

### Not routed in React (API-only)

- `GET /api/executive/drill/{level}/{key}` — consumed by DrillInspector, **no page**.
- `GET /api/risk/cases/{id}`, `/api/fraud/network/{id}`, `/api/cases/{id}` — detail **panels** on domain pages, not unique routes.
- Transaction samples appear inside drill payload when `next_level === "transaction"`; **no** `/transactions/:id` route.

Catch-all `*` → `/`.

---

## 5. Drill architecture (deep dive)

### Where state lives

`frontend/src/lib/drillContext.js` — React state:

`metricId`, `geoLevel`, `geoKey`, `division`, `district`, `slices`, `fy`, `requestedTab`.

Provider: `Layout.js` → all **authenticated** routes share one in-memory drill bag. Login/public do not.

### How filters are passed

- Inspector → API: `useDrillPayload` builds `/executive/drill/{geoLevel}/{geoKey}?metric=&fy=&sliceKeys`.
- Metric page: `metricHref()` copies fy/geo/slices into **URL search params**; MetricDetail reads those independently of DrillContext.
- MIS: `MisFilters` + drill fy/district.
- RBAC: backend `effective_scope` / `X-Perspective` — orthogonal to drill.

### Where DrillInspector is enabled

```js
if (!isExecutivePath(loc.pathname) || !drill.active) return null;
```

`isExecutivePath` = pathname `/` or `/executive/*`. **Forecast, Risk, Fraud, Office, Refund, Citizen, ASR, MetricDetail, Work, Admin: inspector off.**

`active` if `metricId` **or** geo ≠ state **or** any slice.

### Does state survive navigation?

- In-memory: **yes** while staying inside Layout (e.g. `/` → `/forecast` keeps fy/geo, but inspector hides).
- Full reload / login: **lost**.
- `/metrics/:id`: drill memory may still exist, but the page uses **query string**, not context. Inspector hidden. Breadcrumb in inspector is unused on metric page.

### Is URL state used?

| Surface | URL |
|---------|-----|
| DrillContext | **No** (not synced to history) |
| Executive first mount | Reads `?metric&district&tab` once |
| MetricDetail | **Yes** (own params) |
| DrillInspector fetch | Query on the **API** URL, not the browser path |

`setMetricId` **toggles** the same id off — clicking the selected card clears inspector.

### Global vs executive-only

Drill **provider** is global (authenticated). Drill **inspector UX** is executive-only. Domain KPI clicks skip inspector and go to `/metrics`.

### Shortcomings (Phase 1; do not fix here unless later phases)

1. Two sources of truth (context vs metric URL).
2. Inspector lost on metric navigation — users cannot drill geo on `/metrics` via the same panel.
3. No shareable Command Centre URL for geo/slices (except first-load metric/district).
4. Toggle-off `setMetricId` is surprising.
5. Transaction “next level” has no entity route.
6. Domain dashboards do not participate in drill geo at all.
7. Breadcrumbs exist only inside the inspector.

---

## 6. API audit (reuse map)

**Do not add another generic `/api/kpi` surface.** `metric_intel` already covers the intelligence contract.

| Capability | Use | Avoid duplicating |
|------------|-----|-------------------|
| Catalog / definition | `GET /api/metrics`, `GET /api/metrics/{id}` | — |
| Summary | `GET /api/metrics/{id}/summary` | Recompute snapshot in new routes |
| Series | `GET /api/metrics/{id}/series` | Parallel series API |
| Breakdown | `GET /api/metrics/{id}/breakdown` **or** `GET /api/executive/drill/{level}/{key}` | Third breakdown |
| Geography | `GET /api/metrics/{id}/geo` | — |
| Distribution | `GET /api/metrics/{id}/distribution` | — |
| Exceptions | `GET /api/metrics/{id}/exceptions` + `/api/risk/cases` + `/api/cases` | — |
| Evidence | `GET /api/metrics/{id}/evidence` | — |
| Lineage | `GET /api/metrics/{id}/lineage` | — |
| Related | `GET /api/metrics/{id}/related` | — |
| Comparison | `GET /api/metrics/{id}/compare` | — |
| Forecast | `/api/forecast/overview`, `/scenario`, `/api/wave/forecast/*` | Metric series is scaled revenue for many IDs |
| Risk cases | `/api/risk/cases`, `/api/risk/cases/{id}` | — |
| Network | `/api/fraud/overview`, `/api/fraud/network/{id}` | — |
| MIS | `/api/executive/mis`, `/mis/dimensions` | — |
| Certify | `/api/certify/status`, `/workspaces`, `/workspaces/{id}` | — |
| Narrative | `POST /api/metrics/{id}/narrative`, `POST /api/copilot/chat` | — |

Module `GET /api/{forecast,risk,fraud,office,refund,citizen,asr}/overview` remain the **dashboard** payloads (field names). Metric pages should keep using `/api/metrics/*`.

---

## 7. Baseline tests (2026-08-18)

Recorded **before** Phase 2 ID work. Failures below are **pre-existing**, not caused by this phase’s docs/script.

### Frontend

| Check | Command | Result |
|-------|---------|--------|
| Install | `frontend/node_modules` present; Docker `yarn install --frozen-lockfile` | OK (image healthy) |
| a11y | `yarn a11y` | **PASS** |
| Lint CLI | `npx eslint src` | **FAIL** — ESLint 9, no `eslint.config.*` |
| Lint via build | `yarn build` (CRA) | **PASS with warnings** (react-hooks exhaustive-deps: `NetworkGraph.js`, `useFetch.js`, `ExecutiveWorkspaces.js`, `PendingLabs.js`) |
| Unit tests | `CI=true yarn test --watchAll=false --passWithNoTests` | **PASS** — “No tests found” |
| Production build | `yarn build` | **PASS** (~334 kB JS gzip) |
| Docker UI | `maha-nondani-ai-frontend-1` healthy :13000 | OK |

### Backend

| Check | Command | Result |
|-------|---------|--------|
| Import | `docker compose exec backend python -c "import server"` | **PASS** (`MAHA-NONDANI AI`) |
| Health | `curl http://127.0.0.1:18000/api/health` | **PASS** `{"status":"ok"}` |
| pytest as configured | `pytest test_metric_registry.py` | **FAIL** `Missing required plugins: pytest-xdist` (`pytest.ini` requires it; not in `requirements.txt`) |
| pytest without xdist | `pytest -o addopts= -o required_plugins=` | **4 passed** (`test_metric_registry.py`) |
| metric-intel smoke | `python3 backend/scripts/test_metric_intel_smoke.py` (port 18000) | **PASS** catalog 119, REV-06 = 49677.0 |
| drill smoke | `test_drill_smoke.py` | **PASS** |
| MIS smoke | `test_mis_smoke.py` | **PASS** 36 items, REV-08 89.4 |
| certify smoke | `test_certify_smoke.py` | **FAIL** — `BASE=http://127.0.0.1:8000` but Docker publishes **18000** (`Invalid email or password` on empty :8000) |
| Host `python3` pytest | system 3.14 | **FAIL** no pytest module (use venv or Docker) |

### Docker stack at baseline

`backend`, `frontend`, `mongo` all **healthy**.

---

## 8. Risk register

| ID | Risk | Likelihood | Impact | Mitigation (later phases) |
|----|------|------------|--------|---------------------------|
| R1 | Dual ID semantics (MIS REV-07 vs catalog) | High | High | Phase 2 aliases + stakeholder dictionary bump |
| R2 | Nearest-ID mapping hides distinct measures (amount vs count) | High | Medium | New IDs only with `pdf-dict-v2` |
| R3 | Snapshot formulas are proxies, not ledger math | High | High | Do not invent formulas; document lineage |
| R4 | Drill state not URL-serialised | Medium | Medium | Later drill/URL phase |
| R5 | pytest-xdist missing → CI/agent pytest red | High | Low | Add plugin or relax `required_plugins` |
| R6 | Certify smoke port mismatch | High | Low | Align BASE with compose |
| R7 | No frontend unit tests | High | Medium | Add MetricDetail/registry tests later |
| R8 | JWT/dev secrets in compose | Medium | High | Ops rotation; not this phase |
| R9 | Overlay already shipped ahead of Phase 1 spec | — | — | Treat as frozen capability; Phase 2 governs IDs only |
| R10 | Palghar missing on map | Medium | Low | GeoJSON update |

---

## 9. What Phase 1 did **not** do

- Did not rename or merge catalog IDs.
- Did not add per-KPI React pages.
- Did not change snapshot formulas.
- Did not “fix” eslint hook warnings (pre-existing).
- Did not install `pytest-xdist` (recorded as baseline failure).

---

## Next: Phase 2

Govern conflicting IDs and aliases. Canonical keys stay `METRIC_CATALOG`. Document migrations. No mass UI.
