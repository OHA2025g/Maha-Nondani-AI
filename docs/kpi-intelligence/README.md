# KPI Intelligence

Governed metric layer for MAHA-NONDANI. **One metadata-driven page** (`/metrics/:metricId`), not one React page per KPI.

## Current phase

Phase **10** complete (closeout on the generic page). Dictionary remains `pdf-dict-v1` — do not add one page per KPI.

## Artifacts

| File | Purpose |
|------|---------|
| [IMPLEMENTATION_STATE.md](./IMPLEMENTATION_STATE.md) | Live architecture + phase |
| [PHASE_REPORT.md](./PHASE_REPORT.md) | Phase 1–10 exit |
| [KPI_CROSSWALK.md](./KPI_CROSSWALK.md) | Families, collisions, aliases |
| [KPI_MASTER_REGISTRY.md](./KPI_MASTER_REGISTRY.md) | All governed IDs |
| [KPI_DATA_DICTIONARY.md](./KPI_DATA_DICTIONARY.md) | Registry field meanings |
| [FILTER_DIMENSION_REGISTRY.md](./FILTER_DIMENSION_REGISTRY.md) | Dimensions + metric filters |
| [KPI_VISUAL_REGISTRY.md](./KPI_VISUAL_REGISTRY.md) | Visual types + templates |
| [CLICKABILITY_AUDIT.md](./CLICKABILITY_AUDIT.md) | Dashboard KpiCard href audit |
| [WORKSPACE_TILE_AUDIT.md](./WORKSPACE_TILE_AUDIT.md) | Certify workspace + MIS tiles vs CROSSWALK |
| [PDF_DICT_V2_PROPOSAL.md](./PDF_DICT_V2_PROPOSAL.md) | Unsigned dictionary-bump packet (not live) |
| [DEVELOPER_GUIDE.md](./DEVELOPER_GUIDE.md) | Add a KPI without a new page |
| [FINAL_GAP_ANALYSIS.md](./FINAL_GAP_ANALYSIS.md) | P0/P1/P2 / roadmap |
| [DOC_VS_IMPL_GAP.md](./DOC_VS_IMPL_GAP.md) | Docs vs code gap (2026-08-19) |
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
cd backend && python -m pytest test_metric_registry.py test_semantic_layer.py test_metric_service.py test_rev_reg.py test_ops.py test_risk_net.py -q
cd frontend && CI=true yarn test --watchAll=false src/lib/metricQuery.test.js && yarn a11y
```

Canonical IDs live in `backend/metrics.py` (`pdf-dict-v1`). Aliases and collisions live in `backend/config/kpi_governance.py`.
