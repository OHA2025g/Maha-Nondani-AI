# Test plan

1. Registry / semantic / engine / families:
   `cd backend && .venv/bin/python -m pytest test_metric_registry.py test_semantic_layer.py test_metric_service.py test_rev_reg.py test_ops.py test_risk_net.py test_cit_pay_asr.py test_sys_dqa.py test_phase10.py -q`
2. Clickability: `python3 backend/scripts/audit_kpi_clickability.py` (writes `CLICKABILITY_AUDIT.md`; pytest `test_phase10.py` asserts 0 missing hrefs).
3. Governance export: `python3 backend/scripts/export_kpi_semantic.py` and `export_kpi_governance.py`.
4. Authenticated HTTP (API must be up): `python3 backend/scripts/test_metric_intel_smoke.py` and `python3 backend/scripts/test_rbac_jwt_smoke.py`
5. Existing `test_drill_smoke.py`, `test_mis_smoke.py`, `test_certify_smoke.py` when Docker is running.
6. Frontend: `cd frontend && CI=true yarn test --watchAll=false src/lib/metricQuery.test.js src/components/viz/__tests__/Sankey.test.js`
7. `cd frontend && yarn a11y && yarn build` — do **not** use `CI=true yarn build` (pre-existing eslint warnings fail CI).
8. Automated: `cd frontend && E2E_BASE_URL=http://127.0.0.1:13000 E2E_API_URL=http://127.0.0.1:18000 yarn e2e e2e/03-metric-path.spec.js e2e/04-rbac-jwt.spec.js` — HQ Command Centre KPI → `/metrics/REV-06` → district → SRO → Back; JWT geo 403 for DIG/JDR/SRO. Manual: copy URL into a new session (same user) and confirm filters restore. `/metrics/NOT-A-KPI` → unknown. `/metrics/net_revenue_cr` → alias banner. Exception queues: `offset` query + Prev/Next (`metric-exceptions-pager`) when `total` > `limit`; tables `data-table-window`.

## RBAC cases

| Actor | Expect |
|-------|--------|
| Unauthenticated | 401 on `/api/metrics` |
| HQ | Full catalog; unmasked risk assignee |
| DIG | Division clamp |
| JDR/SRO | District clamp; party labels `masked` on NW evidence |
| No `export` | 403 on `/export.csv` |

## Failure states

Unknown metric 404; invalid filter 400; unauthorized module/scope 403; empty marts 200 + empty panels (`MetricEmptyState`); narrative/export labelled decision-support.

## Reconcile reminders

Command Centre revenue rounding vs REV-06; REG-01 vs REG-11 grains; screened 1,250,000 ≠ RSK-01; PAY-01 count ≠ MIS ₹ Cr; certify `score` vs seed `risk_score`.
