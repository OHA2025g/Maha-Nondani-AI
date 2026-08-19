# Developer guide — add a KPI without a new page

**Rule:** Do not create `SomethingDetail.js`. One route exists: `/metrics/:metricId` (`frontend/src/pages/MetricDetail.js`). Registry + semantic layer decide which panels render.

## 1. Define the metric

Add a row to `METRIC_CATALOG` in `backend/metrics.py` (or `EXTRA_CATALOG` in `backend/metric_registry.py` for experimental IDs).

```python
("XYZ-01", "Example Count", "Count(example_flags)", "Operations", "count"),
```

Do **not** invent a formula. Use the signed dictionary (`pdf-dict-v1`) or wait for `pdf-dict-v2`.

Set family prefix (`XYZ`) so `family_for` / `_prefix` can attach filters and visuals. If the prefix is new, add it to `FAMILIES` in `backend/config/kpi_governance.py`.

## 2. Dimensions and filters

If you need a new filter key, add it to `DIMENSIONS` in `backend/semantic/dimensions.py` (id, query_key, sources). Then list it in `FAMILY_FILTERS["XYZ"]` in `backend/semantic/filters.py`.

Existing keys (`fy`, `district`, `sro`, …) can be reused without a new dimension.

## 3. Query / calculation

Prefer overlaying an **existing** mart in `MetricService._snapshot_value`:

- Reuse `compute_kpi_snapshot` (certify constants) as the default.
- Overlay from a collection only when the catalog formula matches that grain.
- Document any dashboard alias with `semantic_gap` in `kpi_governance.py` — never silently overwrite a conflicting number.

Put pure helpers in a module such as `backend/rev_reg.py` / `ops.py` / `risk_net.py` / `cit_pay_asr.py` / `sys_dqa.py`. Keep dashboard files (`Risk.js`, `analytics.py`) unchanged unless you are fixing a local bug.

## 4. Visuals

Add a family template in `backend/semantic/visuals.py` `FAMILY_VISUALS`. `visual_type` must already exist in `VISUAL_TYPES` (kpi, line, table, funnel, heatmap, network, …). The generic page maps types → panels via `page_modules` (`metric_registry.modules_for`) and `panelEnabled`.

If you need a genuinely new chart type, add a component under `frontend/src/components/metric/` and wire it once in `MetricDetail.js`. Do not add a route.

## 5. Drill hierarchy

Set `FAMILY_DRILL["XYZ"]` in `backend/semantic/drill.py`. Levels must be dimensions or named `ENTITIES`. Override a single metric with `METRIC_DRILL_OVERRIDES`.

## 6. Permissions

`module_for` maps the ID prefix to an RBAC module (`executive`, `risk`, `fraud`, …). Row scope still uses `effective_scope` + `filter_districts`. Sensitive evidence must call `log_event` and mask non-HQ PII.

## 7. Register and export

```bash
python3 backend/scripts/export_kpi_semantic.py
python3 backend/scripts/export_kpi_governance.py
cd backend && .venv/bin/python -m pytest test_metric_registry.py test_semantic_layer.py -q
```

The ID is immediately available at:

`/metrics/XYZ-01?fy=2025-26`

No new React page. Command Centre / domain dashboards can link with `metricHref("XYZ-01")`.

## Example: `PAY-06` (signed pdf-dict-v2)

PAY-06 lives in `EXTRA_CATALOG` (`_cr(challan)`, ₹ Cr). PAY-01 stays `Count(challans)`.
`FAMILY_FILTERS["PAY"]` covers both. Overlay maps MIS amount onto PAY-06 only.
