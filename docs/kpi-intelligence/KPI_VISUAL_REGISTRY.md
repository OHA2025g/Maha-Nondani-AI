# KPI visual registry

Visual types already in the frontend (recharts, MaharashtraMap, NetworkGraph, DataTable, KpiCard).
CIT journey Sankey is `frontend/src/components/viz/Sankey.jsx` (consecutive funnel counts). Boxplot is a P50–P90 range from the SRO mart, not fabricated quartiles.
Source: `backend/semantic/visuals.py`.

## Visual types

| Type | Component | Library |
|------|-----------|---------|
| `kpi` | KpiCard | kit |
| `area` | MetricChart | recharts |
| `line` | MetricChart | recharts |
| `bar` | MetricChart | recharts |
| `choropleth` | MaharashtraMap | custom |
| `table` | DataTable | kit |
| `network` | NetworkGraph | custom svg |
| `funnel` | Funnel | viz |
| `pareto` | Pareto | viz |
| `scatter` | MetricAsrScatter | recharts |
| `histogram` | Histogram | viz |
| `waterfall` | Waterfall | viz |
| `stacked` | StackedBar | viz |
| `heatmap` | MatrixHeatmap | viz |
| `sparkline` | SparkCell | viz |
| `treemap` | Treemap | viz |
| `boxplot` | RangeBar | viz |
| `ranked_bar` | RankedBar | viz |
| `bullet` | Bullet | viz |
| `donut` | Donut | viz |
| `range_bar` | RangeBar | viz |
| `matrix_heatmap` | MatrixHeatmap | viz |
| `node_link` | NodeLink | viz |
| `timeline` | Timeline | viz |
| `diverging_bar` | DivergingBar | viz |
| `sankey` | Sankey | viz |

## Family templates

Each metric instantiates the family template with `visual_id = {metric_id}:{template_id}`.
Empty state: show `MetricEmptyState`; do not invent zeros.

| Family | visual_id | type | purpose | query | x | y | drill | comparison |
|--------|-----------|------|---------|-------|---|---|-------|------------|
| REV | `rev.hero` | kpi | current vs target | `/api/metrics/{id}/summary` | — | current_value | open_metric | target |
| REV | `rev.spark` | sparkline | in-hero sparkline | `/api/metrics/{id}/series` | period | value | — | — |
| REV | `rev.trend` | line | monthly + cumulative + target + prior + forecast | `/api/metrics/{id}/series` | period | value | — | prior_fy |
| REV | `rev.waterfall` | waterfall | gross-to-net composition | `/api/metrics/{id}/drivers` | step | value | open_component | — |
| REV | `rev.geo` | choropleth | district contribution | `/api/metrics/{id}/geo` | district | value | set_district | — |
| REV | `rev.breakdown` | table | division / district / SRO / instrument | `/api/metrics/{id}/breakdown` | name | value | next_drill_level | — |
| REV | `rev.mix` | stacked | instrument and urban/rural mix | `/api/metrics/{id}/drivers` | driver | impact | set_article | — |
| REV | `rev.heatmap` | heatmap | district × instrument | `/api/metrics/{id}/drivers` | article | district | set_article | — |
| REV | `rev.drivers` | ranked_bar | descriptive contribution tornado | `/api/metrics/{id}/drivers` | driver | impact | set_article | — |
| REV | `rev.ledger` | table | revenue ledger / transactions | `/api/metrics/{id}/evidence` | id | — | open_transaction | — |
| REG | `reg.hero` | kpi | volume | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| REG | `reg.spark` | sparkline | in-hero sparkline | `/api/metrics/{id}/series` | period | value | — | — |
| REG | `reg.trend` | line | volume and growth over time | `/api/metrics/{id}/series` | period | value | — | prior_fy |
| REG | `reg.geo` | choropleth | district volume / density | `/api/metrics/{id}/geo` | district | value | set_district | — |
| REG | `reg.breakdown` | table | geo breakdown | `/api/metrics/{id}/breakdown` | name | value | next_drill_level | — |
| REG | `reg.treemap` | treemap | instrument mix | `/api/metrics/{id}/drivers` | driver | impact | set_article | — |
| REG | `reg.stacked` | stacked | urban/rural mix | `/api/metrics/{id}/drivers` | driver | impact | set_urbanRural | — |
| REG | `reg.property` | donut | property-use mix | `/api/metrics/{id}/drivers` | driver | impact | set_article | — |
| REG | `reg.heatmap` | heatmap | district × instrument | `/api/metrics/{id}/drivers` | article | district | set_article | — |
| REG | `reg.distribution` | histogram | district / consideration spread | `/api/metrics/{id}/distribution` | bucket | count | — | — |
| REG | `reg.funnel` | funnel | online start → complete → mutation | `/api/metrics/{id}/drivers` | stage | count | — | — |
| REG | `reg.ledger` | table | transaction detail | `/api/metrics/{id}/evidence` | id | — | open_transaction | — |
| RSK | `rsk.hero` | kpi | risk snapshot | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| RSK | `rsk.spark` | sparkline | in-hero sparkline | `/api/metrics/{id}/series` | period | value | — | — |
| RSK | `rsk.trend` | line | case / exposure trend | `/api/metrics/{id}/series` | period | value | — | prior_fy |
| RSK | `rsk.geo` | choropleth | risk heat | `/api/metrics/{id}/geo` | district | value | set_district | — |
| RSK | `rsk.breakdown` | table | division / district / SRO / band / case | `/api/metrics/{id}/breakdown` | name | value | next_drill_level | — |
| RSK | `rsk.histogram` | histogram | score bands | `/api/metrics/{id}/distribution` | bucket | count | — | — |
| RSK | `rsk.waterfall` | waterfall | potential exposure by indicator | `/api/metrics/{id}/drivers` | step | value | — | — |
| RSK | `rsk.funnel` | funnel | alert → review → confirmation | `/api/metrics/{id}/drivers` | stage | count | — | — |
| RSK | `rsk.heatmap` | heatmap | district × reason | `/api/metrics/{id}/drivers` | article | district | set_riskReason | — |
| RSK | `rsk.pareto` | pareto | reason mix | `/api/metrics/{id}/drivers` | driver | impact | set_riskReason | — |
| RSK | `rsk.exceptions` | table | officer review queue | `/api/metrics/{id}/exceptions` | id | — | open_case | — |
| RSK | `rsk.evidence` | table | explainability / case evidence / comparables | `/api/metrics/{id}/evidence` | id | — | open_case | — |
| NW | `nw.hero` | kpi | network load | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| NW | `nw.spark` | sparkline | in-hero sparkline | `/api/metrics/{id}/series` | period | value | — | — |
| NW | `nw.trend` | line | leads in scope | `/api/metrics/{id}/series` | period | value | — | — |
| NW | `nw.geo` | choropleth | network risk map | `/api/metrics/{id}/geo` | district | value | set_district | — |
| NW | `nw.breakdown` | table | district / network / entity / relationship / transaction | `/api/metrics/{id}/breakdown` | name | value | next_drill_level | — |
| NW | `nw.heatmap` | heatmap | district × severity | `/api/metrics/{id}/drivers` | article | district | set_district | — |
| NW | `nw.pareto` | pareto | network exposure / driver composition | `/api/metrics/{id}/drivers` | driver | impact | — | — |
| NW | `nw.histogram` | histogram | network score bands | `/api/metrics/{id}/distribution` | bucket | count | — | — |
| NW | `nw.graph` | node_link | entity graph | `/api/metrics/{id}/drivers` | — | — | select_entity | — |
| NW | `nw.exceptions` | table | leads | `/api/metrics/{id}/exceptions` | id | — | open_network | — |
| NW | `nw.evidence` | table | entity / relationship evidence | `/api/metrics/{id}/evidence` | id | — | select_entity | — |
| PEN | `pen.hero` | kpi | queue size | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| PEN | `pen.spark` | sparkline | in-hero sparkline | `/api/metrics/{id}/series` | period | value | — | — |
| PEN | `pen.trend` | line | inflow vs disposal / SLA | `/api/metrics/{id}/series` | period | value | — | prior_fy |
| PEN | `pen.geo` | choropleth | district/SRO pendency map | `/api/metrics/{id}/geo` | district | value | set_district | — |
| PEN | `pen.breakdown` | table | division / district / SRO / age / case | `/api/metrics/{id}/breakdown` | name | value | next_drill_level | — |
| PEN | `pen.ageing` | histogram | age-bucket backlog histogram | `/api/metrics/{id}/drivers` | bucket | count | set_ageBucket | — |
| PEN | `pen.heatmap` | heatmap | district × age bucket | `/api/metrics/{id}/drivers` | article | district | set_ageBucket | — |
| PEN | `pen.funnel` | funnel | stage bottleneck | `/api/metrics/{id}/drivers` | stage | count | — | — |
| PEN | `pen.waterfall` | waterfall | stage-duration components | `/api/metrics/{id}/drivers` | step | value | — | — |
| PEN | `pen.distribution` | histogram | age / wait spread | `/api/metrics/{id}/distribution` | bucket | count | — | — |
| PEN | `pen.drivers` | pareto | owner / team workload | `/api/metrics/{id}/drivers` | driver | impact | set_officer | — |
| PEN | `pen.timeline` | timeline | case age timeline | `/api/metrics/{id}/evidence` | period | value | open_case | — |
| PEN | `pen.exceptions` | table | SLA breach / preventive queue | `/api/metrics/{id}/exceptions` | id | — | open_case | — |
| PEN | `pen.evidence` | table | case timeline | `/api/metrics/{id}/evidence` | id | — | open_case | — |
| CIT | `cit.hero` | kpi | experience | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| CIT | `cit.spark` | sparkline | in-hero sparkline | `/api/metrics/{id}/series` | period | value | — | — |
| CIT | `cit.trend` | line | CSAT / experience trend | `/api/metrics/{id}/series` | period | value | — | — |
| CIT | `cit.funnel` | funnel | journey drop-off | `/api/metrics/{id}/drivers` | stage | count | set_journeyStage | — |
| CIT | `cit.sankey` | sankey | journey conversion Sankey | `/api/metrics/{id}/drivers` | stage | count | set_journeyStage | — |
| CIT | `cit.languages` | donut | journey language mix | `/api/metrics/{id}/drivers` | driver | impact | — | — |
| CIT | `cit.geo` | choropleth | district grievance / CSAT proxy | `/api/metrics/{id}/geo` | district | value | set_district | — |
| CIT | `cit.breakdown` | table | district / journey / stage | `/api/metrics/{id}/breakdown` | name | value | next_drill_level | — |
| CIT | `cit.heatmap` | heatmap | stage × friction | `/api/metrics/{id}/drivers` | article | district | set_journeyStage | — |
| CIT | `cit.pareto` | pareto | call / grievance drivers | `/api/metrics/{id}/drivers` | driver | impact | — | — |
| CIT | `cit.exceptions` | table | grievance themes | `/api/metrics/{id}/exceptions` | id | — | open_case | — |
| CIT | `cit.evidence` | table | journey evidence | `/api/metrics/{id}/evidence` | id | — | open_case | — |
| ASR | `asr.hero` | kpi | zone evidence | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| ASR | `asr.geo` | choropleth | district divergence | `/api/metrics/{id}/geo` | district | value | set_district | — |
| ASR | `asr.breakdown` | table | zone / comparable | `/api/metrics/{id}/breakdown` | name | value | next_drill_level | — |
| ASR | `asr.scatter` | scatter | market vs ASR | `/api/metrics/{id}/drivers` | asr | market | open_zone | — |
| ASR | `asr.exceptions` | table | revise-up queue | `/api/metrics/{id}/exceptions` | id | — | open_zone | — |
| ASR | `asr.evidence` | table | zone evidence | `/api/metrics/{id}/evidence` | id | — | open_zone | — |
| ASR | `asr.sim` | table | ASR revision simulation | `/api/metrics/{id}/simulate` | — | — | — | — |
| ASR | `asr.histogram` | histogram | ASR rate / confidence bands | `/api/metrics/{id}/distribution` | bucket | count | — | — |
| SYS | `sys.hero` | kpi | availability | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| SYS | `sys.deps` | node_link | dependency / service map | `/api/metrics/{id}/drivers` | driver | impact | — | — |
| SYS | `sys.connectors` | stacked | connector status scorecard | `/api/metrics/{id}/drivers` | status | count | — | — |
| SYS | `sys.exceptions` | table | incident queue | `/api/metrics/{id}/exceptions` | id | — | open_case | — |
| SYS | `sys.evidence` | table | connector evidence | `/api/metrics/{id}/evidence` | id | — | — | — |
| SYS | `sys.lineage` | table | lineage chain | `/api/metrics/{id}/lineage` | step | — | — | — |
| DQA | `dqa.hero` | kpi | quality score | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| DQA | `dqa.geo` | choropleth | district missing-field heat | `/api/metrics/{id}/geo` | district | value | set_district | — |
| DQA | `dqa.heatmap` | heatmap | district × missing fields | `/api/metrics/{id}/drivers` | article | district | set_district | — |
| DQA | `dqa.pareto` | pareto | field completeness | `/api/metrics/{id}/drivers` | driver | impact | — | — |
| DQA | `dqa.exceptions` | table | connector / certification queue | `/api/metrics/{id}/exceptions` | id | — | — | — |
| DQA | `dqa.lineage` | table | lineage chain | `/api/metrics/{id}/lineage` | source | — | — | — |
| DQA | `dqa.evidence` | table | quality evidence | `/api/metrics/{id}/evidence` | id | — | — | — |
| SRV | `srv.hero` | kpi | service KPI | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| SRV | `srv.spark` | sparkline | in-hero sparkline | `/api/metrics/{id}/series` | period | value | — | — |
| SRV | `srv.trend` | line | P50/P90 wait or SLA trend | `/api/metrics/{id}/series` | period | value | — | prior_fy |
| SRV | `srv.geo` | choropleth | office geography | `/api/metrics/{id}/geo` | district | value | set_district | — |
| SRV | `srv.breakdown` | table | SRO / service / case | `/api/metrics/{id}/breakdown` | name | value | next_drill_level | — |
| SRV | `srv.boxplot` | range_bar | P50–P90 wait range by office | `/api/metrics/{id}/drivers` | name | p50 | set_sro | peer |
| SRV | `srv.histogram` | histogram | completion / wait histogram | `/api/metrics/{id}/distribution` | bucket | count | — | — |
| SRV | `srv.waterfall` | waterfall | stage-duration components | `/api/metrics/{id}/drivers` | step | value | — | — |
| SRV | `srv.funnel` | funnel | service process funnel | `/api/metrics/{id}/drivers` | stage | count | — | — |
| SRV | `srv.heatmap` | heatmap | slot × weekday / counter utilisation | `/api/metrics/{id}/drivers` | article | district | set_slot | — |
| SRV | `srv.pareto` | pareto | rejection reason Pareto | `/api/metrics/{id}/drivers` | driver | impact | — | — |
| SRV | `srv.sla_bullet` | bullet | SLA vs target bullet | `/api/metrics/{id}/summary` | — | current_value | — | target |
| SRV | `srv.exceptions` | table | SLA / no-show / high-wait queue | `/api/metrics/{id}/exceptions` | id | — | open_case | — |
| SRV | `srv.evidence` | table | case / appointment evidence | `/api/metrics/{id}/evidence` | id | — | open_case | — |
| CAP | `cap.hero` | kpi | capacity | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| CAP | `cap.spark` | sparkline | in-hero sparkline | `/api/metrics/{id}/series` | period | value | — | — |
| CAP | `cap.trend` | line | staffing / utilisation trend | `/api/metrics/{id}/series` | period | value | — | prior_fy |
| CAP | `cap.geo` | choropleth | capacity gap map | `/api/metrics/{id}/geo` | district | value | set_district | — |
| CAP | `cap.breakdown` | table | office comparison | `/api/metrics/{id}/breakdown` | name | value | next_drill_level | — |
| CAP | `cap.boxplot` | range_bar | peer wait / util range | `/api/metrics/{id}/drivers` | name | p50 | set_sro | peer |
| CAP | `cap.heatmap` | heatmap | slot and counter utilisation | `/api/metrics/{id}/drivers` | article | district | set_slot | — |
| CAP | `cap.drivers` | ranked_bar | demand vs capacity / workload | `/api/metrics/{id}/drivers` | driver | impact | set_sro | — |
| CAP | `cap.gap` | diverging_bar | capacity gap polarity | `/api/metrics/{id}/drivers` | name | gap | set_sro | — |
| CAP | `cap.funnel` | funnel | throughput funnel | `/api/metrics/{id}/drivers` | stage | count | — | — |
| CAP | `cap.waterfall` | waterfall | wait vs utilisation components | `/api/metrics/{id}/drivers` | step | value | — | — |
| CAP | `cap.distribution` | histogram | utilisation / wait spread | `/api/metrics/{id}/distribution` | bucket | count | — | — |
| CAP | `cap.exceptions` | table | overloaded offices | `/api/metrics/{id}/exceptions` | id | — | open_case | — |
| CAP | `cap.evidence` | table | office evidence | `/api/metrics/{id}/evidence` | id | — | open_case | — |
| PAY | `pay.hero` | kpi | challan / recon | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| PAY | `pay.geo` | choropleth | district recon proxy | `/api/metrics/{id}/geo` | district | value | set_district | — |
| PAY | `pay.breakdown` | table | office recon | `/api/metrics/{id}/breakdown` | name | value | next_drill_level | — |
| PAY | `pay.waterfall` | waterfall | challan / deface / bank | `/api/metrics/{id}/drivers` | step | value | — | — |
| PAY | `pay.funnel` | funnel | challan → bank → defacement | `/api/metrics/{id}/drivers` | stage | count | — | — |
| PAY | `pay.exceptions` | table | paid-not-defaced / unmatched queue | `/api/metrics/{id}/exceptions` | id | — | open_case | — |
| PAY | `pay.evidence` | table | recon evidence | `/api/metrics/{id}/evidence` | id | — | — | — |
| PEAK | `peak.hero` | kpi | seasonal peak | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| PEAK | `peak.bar` | bar | month mix | `/api/executive/mis` | month | count | — | — |
| SRO | `sro.hero` | kpi | office rank | `/api/metrics/{id}/summary` | — | current_value | open_metric | — |
| SRO | `sro.table` | table | top/bottom offices | `/api/executive/mis` | sro | value | set_sro | — |

Machine-readable: `backend/config/kpi_semantic.json` → `metrics.*.visuals`.
Page chrome (hero/status/related/narrative) remains in `page_modules`.

## Living visual_id → component checklist (P8 #100)

Keep this table in sync with `backend/semantic/visuals.py` → `VISUAL_TYPES` and `frontend/src/components/metric/MetricVisual.js` → `REGISTERED_VISUAL_TYPES`.

| visual_type | Frontend component | Path | Panel / deep-dive |
|-------------|-------------------|------|-------------------|
| kpi | KpiCard | `kit.js` | hero |
| area / line / bar | MetricChart | `MetricVisual.js` | trend / breakdown |
| choropleth | MaharashtraMap | `MaharashtraMap.js` | geography |
| table | DataTable | `kit.js` | breakdown / evidence / exceptions |
| funnel | Funnel | `viz/Funnel.jsx` | funnel |
| pareto | Pareto | `viz/Pareto.jsx` | drivers |
| scatter | MetricAsrScatter | `MetricExperience.js` | drivers |
| histogram | Histogram | `viz/Histogram.jsx` | distribution |
| waterfall | Waterfall | `viz/Waterfall.jsx` | waterfall |
| stacked | StackedBar | `viz/StackedBar.jsx` | mix |
| heatmap / matrix_heatmap | MatrixHeatmap | `viz/MatrixHeatmap.jsx` | heatmap |
| sparkline | SparkCell | `viz/SparkCell.jsx` | sparkline (hero) |
| treemap | Treemap | `viz/Treemap.jsx` | mix |
| boxplot / range_bar | RangeBar | `viz/RangeBar.jsx` | boxplot |
| ranked_bar | RankedBar | `viz/RankedBar.jsx` | drivers |
| bullet | Bullet | `viz/Bullet.jsx` | boxplot / target |
| donut | Donut | `viz/Donut.jsx` | mix (CIT languages = annotation only) |
| node_link / network | NodeLink | `viz/NodeLink.jsx` | network (SYS) |
| timeline | Timeline | `viz/Timeline.jsx` | timeline |
| diverging_bar | DivergingBar | `viz/DivergingBar.jsx` | drivers |
| sankey | Sankey | `viz/Sankey.jsx` | funnel (CIT journey) |

**Gap rule:** unknown `visual_type` must not invent a chart — `panelForVisualType` / `visualToChartType` return null; deep-dives stay gated by registered types only.
