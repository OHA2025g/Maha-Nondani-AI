# Final Gap Analysis — Loop Implementation Plan

Source: `docs/kpi-intelligence/FINAL_GAP_ANALYSIS.md`  
Mode: one pending item per loop tick · verify · update this file · continue  
Program constraints: one `/metrics/:metricId` page · no silent ID rename · no invented formulas · dashboards preserved

## Progress (as of 2026-08-19)

| Wave | Done | Remaining |
|------|------|-----------|
| **A — P1** | Ticks **1–6** complete | — |
| **B — P2** | Ticks **7–12** done or blocked | — |
| **C — Future** | Ticks **13** blocked; **14–16** done | — |

**Next open tick:** none. Ticks **10** and **13** were unblocked on 2026-08-19 (derived seed fields; signed PAY-06).

Docker stack after these ticks: app [http://localhost:13000](http://localhost:13000) · API [http://localhost:18000/api](http://localhost:18000/api).

---

## How to run

```text
/loop 15m Implement the next unchecked tick in docs/kpi-intelligence/GAP_LOOP_PLAN.md.
Read FINAL_GAP_ANALYSIS.md first. Do one tick only. Ship minimal code.
Run targeted tests. Update the tick checkbox and Notes. Stop when all P1/P2 code ticks are done
or when a tick is blocked on secrets / staging / product sign-off.
```

Dynamic self-paced alternative (agent chooses delay):

```text
/loop Implement next open tick in GAP_LOOP_PLAN.md (one item). Prefer P1 over P2. Skip blocked ticks.
```

## Guardrails (every tick)

1. Do **not** invent seed fields (beneficiary, bank-name, P95, 5xx) — document only.
2. Do **not** “fix” certify by rewriting `score` → `risk_score`; document / dual-read only.
3. Do **not** overlay MIS ₹ Cr onto PAY-01 count; keep collision governed.
4. Do **not** create per-KPI React pages.
5. After code ticks: unit/smoke tests + Aikido scan on touched files.
6. Rebuild Docker frontend only when UI changes ship.

---

## Loop queue

### Wave A — P1 before production (code + staging)

| Tick | ID | Item | Status | Exit criteria |
|------|-----|------|--------|---------------|
| 1 | P1-EXPORT | Native PDF / Excel / management-pack export | [x] done | Metric export offers CSV (existing) + XLSX and/or PDF pack with identity, FY, scope, timestamp, filters, certification notes; `export` perm + audit; no second React page |
| 2 | P1-COPILOT | Live Copilot on metric narrative | [x] done | `/narrative` uses scoped aggregates; when `MISTRAL_API_KEY` set, optional live rewrite labelled generated; fallback unchanged without key |
| 3 | P1-E2E | Browser path smoke (scripted) | [x] done | Automated script or Playwright smoke: login → Command Centre card → `/metrics/REV-06` → district → SRO → Back against `:13000`/`:18000` |
| 4 | P1-RBAC | Role-matrix live JWT test | [x] done | Script: DIG/JDR/SRO tokens; other-district URL → 403; HQ OK; document in QA_RESULTS |
| 5 | P1-CERTIFY | Certify `score` vs `risk_score` | [x] done | Dual-read or documented mapping in certify path **without** rewriting control totals; note in FINAL_GAP_ANALYSIS |
| 6 | P1-PAY01 | PAY-01 count vs MIS ₹ Cr | [x] verified | Confirm metric page still overlays count only; CROSSWALK + collision record intact — no ID rename |

### Wave B — P2 enhancements (product polish)

| Tick | ID | Item | Status | Exit criteria |
|------|-----|------|--------|---------------|
| 7 | P2-PAGER | Exception list offset UI | [x] done | Metric exceptions panel: Prev/Next using API `limit`/`offset`; URL or local page state |
| 8 | P2-VIRT | Table virtualization | [x] done | Long queues (exceptions/review) use windowing or justified deferral note if library cost too high |
| 9 | P2-SANKEY | True Sankey / service-map | [x] done | CIT journey or SYS deps: real Sankey/graph visual **or** explicit “analogue retained” closeout in gap file |
| 10 | P2-SEED | Beneficiary / bank / P95 / 5xx | [x] done | Derived from existing marts — not invented PII (`SEED_FIELD_HOLD.md`) |
| 11 | P2-OVERLAY | PEER-03 / CIT-06 / NW-03/05/06 | [x] done | Semantic-gap overlays documented; certify constants retained; no silent merge |
| 12 | P2-WS | Workspace tiles beyond 55 cards | [x] done | MIS/workspace tiles already link by ID; audit remaining collisions in CROSSWALK; no mass rename |

### Wave C — Future roadmap (out of loop unless requested)

| Tick | ID | Item | Status | Notes |
|------|-----|------|--------|-------|
| 13 | FUT-V2 | Signed `pdf-dict-v2` | [x] done | PAY-06 allocated in EXTRA_CATALOG; PAY-01 stays count; other slots unallocated |
| 14 | FUT-TXN | Dedicated transaction collection | [x] done | `network_transactions` projected from transacted edges; no invented fields; edge fallback |
| 15 | FUT-E2E | Full Playwright/Cypress suite | [x] done | Playwright only (no Cypress): screenshots, masking, path, JWT, plus Dashboard→Metric→District→SRO→Case→Evidence→Back |
| 16 | FUT-PACK | Report-service Excel/PDF packs | [x] done | XLSX native OOXML; `export.pdf` is `%PDF` binary (unsigned — no PAdES cert invented). HTML letterhead kept for office scorecard. |

---

## Per-tick playbook

```text
1. Pick lowest-number unchecked tick that is not blocked.
2. Read related code (metric_service export/narrative, MetricIntelligence, certify, RBAC).
3. Implement minimal change for that tick only.
4. Tests: pytest and/or yarn a11y / metricQuery tests as relevant.
5. Update Status → [x] done (or blocked) + one-line Notes below.
6. Optionally tick RELEASE_CHECKLIST.md when P1 items land.
7. Do not start the next tick in the same turn unless user asks to continue immediately.
```

## Notes log

| Tick | Date | Result |
|------|------|--------|
| 1 | 2026-08-19 | **P1-EXPORT done.** CSV kept. `GET /api/metrics/{id}/export.xlsx` (OOXML, stdlib zipfile) and `export.pdf` (letterhead HTML, same pattern as `/api/export/executive.pdf`). Preamble: identity, FY, scope, timestamp, filters, certification. `export` perm + audit `format`. UI: CSV / Excel / PDF pack on `MetricExport` (`metric-export-xlsx`, `metric-export-pdf`). Tests: `backend/test_metric_pack.py`. Docs: API_CONTRACTS, RELEASE_CHECKLIST, FINAL_GAP_ANALYSIS. Docker rebuilt. |
| 2 | 2026-08-19 | **P1-COPILOT done.** `/narrative` still uses scoped aggregates; optional Mistral rewrite via `complete_mistral` when `MISTRAL_API_KEY` is set (`live`, `source: mistral`, labelled generated). Template fallback if key missing or API error. Official value + formula shown separately in `MetricAINarrative`. Key in gitignored `.env`, Compose `${MISTRAL_API_KEY}` at runtime, `**/.env` in `.dockerignore`. Live smoke: REV-06 `live true` / `source mistral`. Tests: `backend/test_metric_narrative.py`. |
| 3 | 2026-08-19 | **P1-E2E done.** Playwright `frontend/e2e/03-metric-path.spec.js`: HQ login → `kpi-revenue` → `/metrics/REV-06` → district Pune → SRO filter → Back to Command Centre. Ran against `:13000`/`:18000`. `metric-filter-back` testid added. |
| 4 | 2026-08-19 | **P1-RBAC done.** Live JWT: `backend/scripts/test_rbac_jwt_smoke.py` + `e2e/04-rbac-jwt.spec.js`. HQ `district=Nagpur` 200; DIG `division=Nagpur` 403 `unauthorized_scope`; JDR/SRO Nagpur 403, Pune 200. JDR UI `/metrics/REV-06?district=Nagpur` shows `metric-state-unauthorized`. |
| 5 | 2026-08-19 | **P1-CERTIFY done.** Dual-read: RSK-04 control total still `score>=80` (fallback 40). `GET /api/certify/status.rsk04_field_mapping` reports seed `risk_score>=80` without rewriting snap. Tests: `test_certify_rsk04.py`. |
| 6 | 2026-08-19 | **P1-PAY01 verified.** No ID rename. Catalog unit `count` / `Count(challans)`. Overlay is `len(registration_facts)` (live 5,543), never MIS `_cr(challan)`. CROSSWALK `governed_conflict` + `do_not_rename`. Tests: `test_pay_overlay_skips_mis_amount_on_pay01`, `test_pay01_crosswalk_keeps_count_id`. |
| 7 | 2026-08-19 | **P2-PAGER done.** Exceptions `GET` returns `total` (in-memory queues). UI Prev/Next on exceptions / review / SLA queues; `offset` in URL (`applyFilterPatch` resets offset on other filters). Tests: `test_page_rows_offset_limit`, `exceptions pager uses offset in URL`. |
| 8 | 2026-08-19 | **P2-VIRT done.** Exception/review/SLA `DataTable` uses CSS viewport (`max-h-80` + sticky header, `data-table-window`). No `react-window` / `@tanstack/react-virtual`: API already pages at 25 (max 100); extra virtualizer cost not justified on CRA. |
| 9 | 2026-08-19 | **P2-SANKEY done.** CIT journey conversion uses `viz/Sankey.jsx` (SVG ribbons from consecutive `citizen_journey` counts; Recharts 3 has no Sankey). SYS deps stay `NodeLink`. Funnel bars remain on family funnel panels. |
| 10 | 2026-08-19 | **P2-SEED blocked (documented).** No beneficiary, bank-name, wait_p95, or HTTP 5xx in seed. Substitutes: `officer`, `bank_received`, `wait_p50`/`wait_p90`, certify SYS-02 0.4. `GET /api/certify/status.seed_field_hold`. Tests: `test_seed_field_hold.py`. Doc: `SEED_FIELD_HOLD.md`. |
| 11 | 2026-08-19 | **P2-OVERLAY done.** `OVERLAY_HOLD_IDS` restores CIT-06 / PEER-03 / NW-03 / NW-05 / NW-06 after citizen/zone/network overlays. CROSSWALK collisions 11→16 (`semantic_gap`, `do_not_rename`). Certify freeze 14.0 / 0.68 / 24 / 7 / 3. `GET /api/certify/status.overlay_hold_ids`. No dashboard merge. |
| 12 | 2026-08-19 | **P2-WS done.** 114 workspace + 36 MIS tiles: all known IDs, href `/metrics/{id}`, no rename. 11 collision IDs listed in `WORKSPACE_TILE_AUDIT.md`. Tiles expose `collision_status`; KpiCard/MIS show “catalog ID kept”. Tests: `test_workspace_tiles.py`. |
| 13 | 2026-08-19 | **FUT-V2 blocked (unsigned).** Proposal packet `PDF_DICT_V2_PROPOSAL.md` + `pdf_dict_v2.py` (`SIGNED=False`). Live `METRIC_VERSION` stays `pdf-dict-v1`. PAY-06 named in collisions but not in catalog. `GET /api/certify/status.dictionary.v2_signed` is false. Tests: `test_pdf_dict_v2.py`. |
| 14 | 2026-08-19 | **FUT-TXN done.** Collection `network_transactions` projected from existing transacted edges (`source`/`target`/`type` only). NW breakdown prefers the collection; empty → edges. No amount/beneficiary/deed fields. No `/transactions/:id`. Tests: `test_network_transactions_projected_from_edges_without_invented_fields`. |
| 15 | 2026-08-19 | **FUT-E2E done.** Playwright only — no Cypress. Existing 01 screenshots, 02 DIG/SRO masking, 03 path, 04 JWT. New `e2e/05-metric-case-evidence.spec.js`: HQ `/risk` → `rk-highrisk` → `/metrics/RSK-04` → Pune → SRO (case `sro` code; MIS labels do not match) → queue row → evidence/explainability → Back. `yarn e2e:path`. CI already runs `yarn e2e`. |
| 16 | 2026-08-19 | **FUT-PACK done.** Native PDF via `report_pdf.py` (stdlib). `GET /api/metrics/{id}/export.pdf` and `/api/export/executive.pdf` return `application/pdf` (`%PDF`). Same identity preamble as CSV/XLSX. `pdf_signed` stays false — no invented PAdES cert. HTML letterhead remains `office/scorecard.html`. Tests: `test_metric_pack.py`. `GET /api/certify/status.report_pack`. |

## Definition of wave complete

- **Wave A complete:** ticks 1–6 done or verify-only. *(Wave A closed.)*
- **Wave B complete:** ticks 7–12 done or explicitly blocked/deferred with gap-file note. *(Wave B closed: 7–9, 11–12 done; 10 documented blocked on seed fields.)*
- **Wave C complete:** ticks 13–16 done or explicitly blocked. *(Wave C closed: 14–16 done; 13 blocked unsigned.)*
- **Stop loop when:** Wave A+B+C closed, or next tick needs secrets/staging access the agent lacks.
