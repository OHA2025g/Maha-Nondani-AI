# Test plan

1. Registry / semantic / engine / families:
   `cd backend && python -m pytest test_metric_registry.py test_semantic_layer.py test_metric_service.py test_rev_reg.py test_ops.py test_risk_net.py test_cit_pay_asr.py test_sys_dqa.py test_pdf_dict_v2.py test_metric_pack.py test_workspace_tiles.py test_seed_field_hold.py test_certify_rsk04.py -q`
2. Clickability: `python3 backend/scripts/audit_kpi_clickability.py` (writes `CLICKABILITY_AUDIT.md`).
3. Governance export: `python3 backend/scripts/export_kpi_semantic.py` and `export_kpi_governance.py`.
4. Authenticated HTTP (API must be up): `python3 backend/scripts/test_metric_intel_smoke.py` and `python3 backend/scripts/test_rbac_jwt_smoke.py`
5. Existing `test_drill_smoke.py`, `test_mis_smoke.py`, `test_certify_smoke.py` when Docker is running.
6. Frontend: `cd frontend && CI=true yarn test --watchAll=false src/lib/metricQuery.test.js src/components/viz/__tests__/Sankey.test.js`
7. `cd frontend && yarn a11y && yarn build` — do **not** use `CI=true yarn build` (pre-existing eslint warnings fail CI).
8. Playwright (API `:18000`, UI `:13000`):
   - `e2e/03-metric-path.spec.js` — Command Centre → REV-06 → district → SRO → Back; **map click** and **heatmap cell** write `district=` / `article=` to the URL
   - `e2e/04-rbac-jwt.spec.js` — DIG/JDR/SRO geo 403 matrix
   - `e2e/05-metric-case-evidence.spec.js` — Risk → RSK-04 → district → SRO → queue → evidence → Back
   - Optional command-centre specs: `e2e/06-division-command.spec.js`, `07-district-command.spec.js`, `08-sro-command.spec.js`
9. Manual: copy a metric URL into a new session (same user) and confirm filters restore. `/metrics/NOT-A-KPI` → unknown. `/metrics/net_revenue_cr` → alias banner. Exception queues: `offset` + Prev/Next (`metric-exceptions-pager`); tables `data-table-window`.

## RBAC cases

| Actor | Expect |
|-------|--------|
| Unauthenticated | 401 on `/api/metrics` |
| HQ | Full catalog; unmasked risk assignee |
| DIG | Division clamp |
| JDR/SRO | District clamp; party labels `masked` on NW evidence |
| No `export` | 403 on `/export.csv` / `.xlsx` / `.pdf` |

## Failure states

Unknown metric 404; invalid filter 400; unauthorized module/scope 403; empty marts 200 + empty panels (`MetricEmptyState`); narrative/export labelled decision-support.

## Reconcile reminders

Command Centre revenue rounding vs REV-06; REG-01 vs REG-11 grains; screened 1,250,000 ≠ RSK-01; PAY-01 count ≠ MIS ₹ Cr; certify `score` vs seed `risk_score`.
