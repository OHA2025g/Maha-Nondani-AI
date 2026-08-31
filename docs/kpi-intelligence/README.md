# KPI Intelligence

Governed metric layer for MAHA-NONDANI. **One metadata-driven page** (`/metrics/:metricId`), not one React page per KPI.

## Current status

**Program complete** (2026-08-20): gap-loop waves A–C closed; 10-phase drill/visual plan P1–P10 shipped. Live catalog rows remain `pdf-dict-v1`; **PAY-06** is allocated in `EXTRA_CATALOG` (PAY-01 stays count). Do not add one page per KPI.

## Artifacts

| File | Purpose |
|------|---------|
| [IMPLEMENTATION_STATE.md](./IMPLEMENTATION_STATE.md) | Live architecture + phase decisions |
| [PHASE_REPORT.md](./PHASE_REPORT.md) | Phase 1–10 exit (historical notes + closeout) |
| [GAP_LOOP_PLAN.md](./GAP_LOOP_PLAN.md) | P1/P2/Wave C tick queue (closed) |
| [FINAL_GAP_ANALYSIS.md](./FINAL_GAP_ANALYSIS.md) | P0/P1/P2 / roadmap |
| [DOC_VS_IMPL_GAP.md](./DOC_VS_IMPL_GAP.md) | Docs vs code gap tracker |
| [QA_RESULTS.md](./QA_RESULTS.md) | Verification results |
| [TEST_PLAN.md](./TEST_PLAN.md) | Pytest / a11y / Playwright commands |
| [RELEASE_CHECKLIST.md](./RELEASE_CHECKLIST.md) | Release gates |
| [API_CONTRACTS.md](./API_CONTRACTS.md) | Metric API contracts |
| [SECURITY_MODEL.md](./SECURITY_MODEL.md) | RBAC, audit, export, PII |
| [SEED_FIELD_HOLD.md](./SEED_FIELD_HOLD.md) | Derived seed substitutes (no invented PII) |
| [KPI_CROSSWALK.md](./KPI_CROSSWALK.md) | Families, collisions, aliases |
| [KPI_MASTER_REGISTRY.md](./KPI_MASTER_REGISTRY.md) | All governed IDs |
| [KPI_DATA_DICTIONARY.md](./KPI_DATA_DICTIONARY.md) | Registry field meanings |
| [FILTER_DIMENSION_REGISTRY.md](./FILTER_DIMENSION_REGISTRY.md) | Dimensions + metric filters |
| [KPI_DRILL_REGISTRY.md](./KPI_DRILL_REGISTRY.md) | Family drill paths + named entities |
| [KPI_VISUAL_REGISTRY.md](./KPI_VISUAL_REGISTRY.md) | Visual types + templates |
| [CLICKABILITY_AUDIT.md](./CLICKABILITY_AUDIT.md) | Dashboard KpiCard href audit |
| [WORKSPACE_TILE_AUDIT.md](./WORKSPACE_TILE_AUDIT.md) | Certify workspace + MIS tiles vs CROSSWALK |
| [PDF_DICT_V2_PROPOSAL.md](./PDF_DICT_V2_PROPOSAL.md) | pdf-dict-v2 proposal; PAY-06 allocated |
| [DEVELOPER_GUIDE.md](./DEVELOPER_GUIDE.md) | Add a KPI without a new page |
| [MIGRATION_PLAN.md](./MIGRATION_PLAN.md) | Compatibility / no silent rename |
| [dashboard_metric_inventory.json](./dashboard_metric_inventory.json) | Dashboard cards |
| `backend/config/kpi_crosswalk.json` | Structured crosswalk |
| `backend/config/kpi_semantic.json` | Semantic pack (generated) |

## Commands

```bash
python3 backend/scripts/build_dashboard_metric_inventory.py
python3 backend/scripts/audit_workspace_tiles.py
python3 backend/scripts/export_pdf_dict_v2_proposal.py
python3 backend/scripts/export_kpi_governance.py
python3 backend/scripts/export_kpi_semantic.py
cd backend && python -m pytest test_metric_registry.py test_semantic_layer.py test_metric_service.py test_rev_reg.py test_ops.py test_risk_net.py test_cit_pay_asr.py test_sys_dqa.py test_pdf_dict_v2.py -q
cd frontend && CI=true yarn test --watchAll=false src/lib/metricQuery.test.js && yarn a11y
cd frontend && E2E_BASE_URL=http://127.0.0.1:13000 E2E_API_URL=http://127.0.0.1:18000 yarn e2e e2e/03-metric-path.spec.js e2e/04-rbac-jwt.spec.js e2e/05-metric-case-evidence.spec.js
```

Canonical IDs live in `backend/metrics.py` (`pdf-dict-v1`). Aliases and collisions live in `backend/config/kpi_governance.py`. PAY-06 amount lives in `EXTRA_CATALOG` only.
