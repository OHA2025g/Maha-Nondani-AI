# Migration plan (KPI identity)

**Dictionary version:** `pdf-dict-v1`  
**Rule:** Do **not** mass-rename catalog IDs in application code.

## What is compatible today

| Surface | Behaviour |
|---------|-----------|
| `GET /api/metrics/{id}` | Resolves field names and display aliases via `resolve_metric_id`. Alias use is audit-logged (`view_deprecated_alias`). |
| Dashboard overview APIs | Keep existing field keys (`net_revenue_cr`, `screened`, …). |
| Command Centre / MIS | Keep existing metric IDs on tiles. |
| Frontend `KpiCard href` | Already uses catalog IDs (or extras). |
| Certify fixtures | Still keyed by catalog IDs. |

## Search before any ID change

Before replacing an ID, search the entire repo for:

```
REV-07  PAY-01  PAY-04  PEN-07  ZONE-02  SRV-01  CAP-07
PEAK-01  SRO-REV  SRO-GROWTH  SRO-LOW
net_revenue_cr  pending_amount_cr  completion_rate
```

Files that currently bind IDs:

- `backend/metrics.py`
- `backend/metric_registry.py`
- `backend/config/kpi_governance.py`
- `backend/config/kpi_crosswalk.json`
- `backend/mis.py`
- `backend/certify.py`
- `backend/analytics.py`
- `backend/metric_intel.py`
- `backend/fixtures/control_totals/*.json`
- `frontend/src/lib/metricLinks.js`
- `frontend/src/lib/drillLinks.js`
- `frontend/src/pages/*.js`
- `docs/kpi-intelligence/*`

## Collisions that must NOT be “fixed” by a silent rename

See `KPI_CROSSWALK.md`. Especially:

- **REV-07** catalog Prior Year Net vs MIS comparison-view title
- **PAY-01** catalog count vs MIS ₹ Cr
- **PAY-04** catalog bank receipts vs MIS 3-way-recon title
- Dashboard nearest-aliases (`pending_amount_cr` → PEN-07, `total_sros` → CAP-07, …)

Those need a signed `pdf-dict-v2` (new IDs + certify freeze) if product wants distinct metrics.

## Rollout order (when a dictionary bump is approved)

1. Add new IDs to `METRIC_CATALOG` with `METRIC_VERSION = pdf-dict-v2`.
2. Add aliases: old field → new ID **or** keep old ID as canonical and add the new ID alongside.
3. Freeze new control totals.
4. Point UI hrefs at canonical IDs (aliases still resolve).
5. Do not delete overview field keys in the same release.

## Rollback

Revert frontend first. Backend alias routes unused are harmless. No Mongo schema change in this phase.

## This phase (Phase 2)

No breaking mass rename was performed. Aliases and collision records were added.

An **unsigned** `pdf-dict-v2` proposal lives in `docs/kpi-intelligence/PDF_DICT_V2_PROPOSAL.md`. It does not change live IDs.

