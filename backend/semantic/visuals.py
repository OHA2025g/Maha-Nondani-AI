"""Visual types that exist in the codebase, plus family templates."""
from __future__ import annotations

# visual_type values must match components already in frontend or documented extensions.
# `path` is relative to the repo root — CI asserts the file exists.

VISUAL_TYPES = {
    "kpi": {"component": "KpiCard", "lib": "kit", "path": "frontend/src/components/kit.js"},
    "area": {"component": "MetricChart", "lib": "recharts", "path": "frontend/src/components/metric/MetricVisual.js"},
    "line": {"component": "MetricChart", "lib": "recharts", "path": "frontend/src/components/metric/MetricVisual.js"},
    "bar": {"component": "MetricChart", "lib": "recharts", "path": "frontend/src/components/metric/MetricVisual.js"},
    "choropleth": {"component": "MaharashtraMap", "lib": "custom", "path": "frontend/src/components/MaharashtraMap.js"},
    "table": {"component": "DataTable", "lib": "kit", "path": "frontend/src/components/kit.js"},
    "network": {"component": "NetworkGraph", "lib": "custom svg", "path": "frontend/src/components/NetworkGraph.js"},
    "funnel": {"component": "Funnel", "lib": "viz", "path": "frontend/src/components/viz/Funnel.jsx"},
    "pareto": {"component": "Pareto", "lib": "viz", "path": "frontend/src/components/viz/Pareto.jsx"},
    "scatter": {"component": "MetricAsrScatter", "lib": "recharts", "path": "frontend/src/components/metric/MetricExperience.js"},
    "histogram": {"component": "Histogram", "lib": "viz", "path": "frontend/src/components/viz/Histogram.jsx"},
    "waterfall": {"component": "Waterfall", "lib": "viz", "path": "frontend/src/components/viz/Waterfall.jsx"},
    "stacked": {"component": "StackedBar", "lib": "viz", "path": "frontend/src/components/viz/StackedBar.jsx"},
    "heatmap": {"component": "MatrixHeatmap", "lib": "viz", "path": "frontend/src/components/viz/MatrixHeatmap.jsx"},
    "sparkline": {"component": "SparkCell", "lib": "viz", "path": "frontend/src/components/viz/SparkCell.jsx"},
    "treemap": {"component": "Treemap", "lib": "viz", "path": "frontend/src/components/viz/Treemap.jsx"},
    "boxplot": {"component": "RangeBar", "lib": "viz", "path": "frontend/src/components/viz/RangeBar.jsx"},
    # New shared primitives — registered so all metric pages inherit via visuals[].
    "ranked_bar": {"component": "RankedBar", "lib": "viz", "path": "frontend/src/components/viz/RankedBar.jsx"},
    "bullet": {"component": "Bullet", "lib": "viz", "path": "frontend/src/components/viz/Bullet.jsx"},
    "donut": {"component": "Donut", "lib": "viz", "path": "frontend/src/components/viz/Donut.jsx"},
    "range_bar": {"component": "RangeBar", "lib": "viz", "path": "frontend/src/components/viz/RangeBar.jsx"},
    "matrix_heatmap": {"component": "MatrixHeatmap", "lib": "viz", "path": "frontend/src/components/viz/MatrixHeatmap.jsx"},
    "node_link": {"component": "NodeLink", "lib": "viz", "path": "frontend/src/components/viz/NodeLink.jsx"},
    "timeline": {"component": "Timeline", "lib": "viz", "path": "frontend/src/components/viz/Timeline.jsx"},
    "diverging_bar": {"component": "DivergingBar", "lib": "viz", "path": "frontend/src/components/viz/DivergingBar.jsx"},
    "sankey": {"component": "Sankey", "lib": "viz", "path": "frontend/src/components/viz/Sankey.jsx"},
}

EMPTY = "show MetricEmptyState; do not invent zeros"

FAMILY_VISUALS: dict[str, list[dict]] = {
    "REV": [
        {"visual_id": "rev.hero", "visual_type": "kpi", "purpose": "current vs target", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": "target"},
        {"visual_id": "rev.spark", "visual_type": "sparkline", "purpose": "in-hero sparkline", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value"], "drill_action": None, "comparison_mode": None},
        {"visual_id": "rev.trend", "visual_type": "line", "purpose": "monthly + cumulative + target + prior + forecast", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value", "target", "cumulative", "prior", "forecast"], "drill_action": None, "comparison_mode": "prior_fy"},
        {"visual_id": "rev.waterfall", "visual_type": "waterfall", "purpose": "gross-to-net composition", "query": "/api/metrics/{id}/drivers", "x": "step", "y": "value", "series": None, "drill_action": "open_component", "comparison_mode": None},
        {"visual_id": "rev.geo", "visual_type": "choropleth", "purpose": "district contribution", "query": "/api/metrics/{id}/geo", "x": "district", "y": "value", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "rev.breakdown", "visual_type": "table", "purpose": "division / district / SRO / instrument", "query": "/api/metrics/{id}/breakdown", "x": "name", "y": "value", "series": None, "drill_action": "next_drill_level", "comparison_mode": None},
        {"visual_id": "rev.mix", "visual_type": "stacked", "purpose": "instrument and urban/rural mix", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": "set_article", "comparison_mode": None},
        {"visual_id": "rev.heatmap", "visual_type": "heatmap", "purpose": "district × instrument", "query": "/api/metrics/{id}/drivers", "x": "article", "y": "district", "series": None, "drill_action": "set_article", "comparison_mode": None},
        {"visual_id": "rev.drivers", "visual_type": "ranked_bar", "purpose": "descriptive contribution tornado", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": "set_article", "comparison_mode": None},
        {"visual_id": "rev.ledger", "visual_type": "table", "purpose": "revenue ledger / transactions", "query": "/api/metrics/{id}/evidence", "x": "id", "y": None, "series": None, "drill_action": "open_transaction", "comparison_mode": None},
    ],
    "REG": [
        {"visual_id": "reg.hero", "visual_type": "kpi", "purpose": "volume", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "reg.spark", "visual_type": "sparkline", "purpose": "in-hero sparkline", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value"], "drill_action": None, "comparison_mode": None},
        {"visual_id": "reg.trend", "visual_type": "line", "purpose": "volume and growth over time", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value", "prior"], "drill_action": None, "comparison_mode": "prior_fy"},
        {"visual_id": "reg.geo", "visual_type": "choropleth", "purpose": "district volume / density", "query": "/api/metrics/{id}/geo", "x": "district", "y": "value", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "reg.breakdown", "visual_type": "table", "purpose": "geo breakdown", "query": "/api/metrics/{id}/breakdown", "x": "name", "y": "value", "series": None, "drill_action": "next_drill_level", "comparison_mode": None},
        {"visual_id": "reg.treemap", "visual_type": "treemap", "purpose": "instrument mix", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": "set_article", "comparison_mode": None},
        {"visual_id": "reg.stacked", "visual_type": "stacked", "purpose": "urban/rural mix", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": "set_urbanRural", "comparison_mode": None},
        {"visual_id": "reg.property", "visual_type": "donut", "purpose": "property-use mix", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": "set_article", "comparison_mode": None},
        {"visual_id": "reg.heatmap", "visual_type": "heatmap", "purpose": "district × instrument", "query": "/api/metrics/{id}/drivers", "x": "article", "y": "district", "series": None, "drill_action": "set_article", "comparison_mode": None},
        {"visual_id": "reg.distribution", "visual_type": "histogram", "purpose": "district / consideration spread", "query": "/api/metrics/{id}/distribution", "x": "bucket", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "reg.funnel", "visual_type": "funnel", "purpose": "online start → complete → mutation", "query": "/api/metrics/{id}/drivers", "x": "stage", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "reg.ledger", "visual_type": "table", "purpose": "transaction detail", "query": "/api/metrics/{id}/evidence", "x": "id", "y": None, "series": None, "drill_action": "open_transaction", "comparison_mode": None},
    ],
    "RSK": [
        {"visual_id": "rsk.hero", "visual_type": "kpi", "purpose": "risk snapshot", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "rsk.spark", "visual_type": "sparkline", "purpose": "in-hero sparkline", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value"], "drill_action": None, "comparison_mode": None},
        {"visual_id": "rsk.trend", "visual_type": "line", "purpose": "case / exposure trend", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value"], "drill_action": None, "comparison_mode": "prior_fy"},
        {"visual_id": "rsk.geo", "visual_type": "choropleth", "purpose": "risk heat", "query": "/api/metrics/{id}/geo", "x": "district", "y": "value", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "rsk.breakdown", "visual_type": "table", "purpose": "division / district / SRO / band / case", "query": "/api/metrics/{id}/breakdown", "x": "name", "y": "value", "series": None, "drill_action": "next_drill_level", "comparison_mode": None},
        {"visual_id": "rsk.histogram", "visual_type": "histogram", "purpose": "score bands", "query": "/api/metrics/{id}/distribution", "x": "bucket", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "rsk.waterfall", "visual_type": "waterfall", "purpose": "potential exposure by indicator", "query": "/api/metrics/{id}/drivers", "x": "step", "y": "value", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "rsk.funnel", "visual_type": "funnel", "purpose": "alert → review → confirmation", "query": "/api/metrics/{id}/drivers", "x": "stage", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "rsk.heatmap", "visual_type": "heatmap", "purpose": "district × reason", "query": "/api/metrics/{id}/drivers", "x": "riskReason", "y": "district", "series": None, "drill_action": "set_riskReason", "comparison_mode": None},
        {"visual_id": "rsk.pareto", "visual_type": "pareto", "purpose": "reason mix", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": "set_riskReason", "comparison_mode": None},
        {"visual_id": "rsk.exceptions", "visual_type": "table", "purpose": "officer review queue", "query": "/api/metrics/{id}/exceptions", "x": "id", "y": None, "series": None, "drill_action": "open_case", "comparison_mode": None},
        {"visual_id": "rsk.evidence", "visual_type": "table", "purpose": "explainability / case evidence / comparables", "query": "/api/metrics/{id}/evidence", "x": "id", "y": None, "series": None, "drill_action": "open_case", "comparison_mode": None},
    ],
    "NW": [
        {"visual_id": "nw.hero", "visual_type": "kpi", "purpose": "network load", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "nw.spark", "visual_type": "sparkline", "purpose": "in-hero sparkline", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value"], "drill_action": None, "comparison_mode": None},
        {"visual_id": "nw.trend", "visual_type": "line", "purpose": "leads in scope", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value"], "drill_action": None, "comparison_mode": None},
        {"visual_id": "nw.geo", "visual_type": "choropleth", "purpose": "network risk map", "query": "/api/metrics/{id}/geo", "x": "district", "y": "value", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "nw.breakdown", "visual_type": "table", "purpose": "district / network / entity / relationship / transaction", "query": "/api/metrics/{id}/breakdown", "x": "name", "y": "value", "series": None, "drill_action": "next_drill_level", "comparison_mode": None},
        {"visual_id": "nw.heatmap", "visual_type": "heatmap", "purpose": "district × severity", "query": "/api/metrics/{id}/drivers", "x": "severity", "y": "district", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "nw.pareto", "visual_type": "pareto", "purpose": "network exposure / driver composition", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "nw.histogram", "visual_type": "histogram", "purpose": "network score bands", "query": "/api/metrics/{id}/distribution", "x": "bucket", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "nw.graph", "visual_type": "node_link", "purpose": "entity graph", "query": "/api/metrics/{id}/drivers", "x": None, "y": None, "series": None, "drill_action": "select_entity", "comparison_mode": None},
        {"visual_id": "nw.exceptions", "visual_type": "table", "purpose": "leads", "query": "/api/metrics/{id}/exceptions", "x": "id", "y": None, "series": None, "drill_action": "open_network", "comparison_mode": None},
        {"visual_id": "nw.evidence", "visual_type": "table", "purpose": "entity / relationship evidence", "query": "/api/metrics/{id}/evidence", "x": "id", "y": None, "series": None, "drill_action": "select_entity", "comparison_mode": None},
    ],
    "PEN": [
        {"visual_id": "pen.hero", "visual_type": "kpi", "purpose": "queue size", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "pen.spark", "visual_type": "sparkline", "purpose": "in-hero sparkline", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value"], "drill_action": None, "comparison_mode": None},
        {"visual_id": "pen.trend", "visual_type": "line", "purpose": "inflow vs disposal / SLA", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value", "inflow", "outflow", "cumulative"], "drill_action": None, "comparison_mode": "prior_fy"},
        {"visual_id": "pen.geo", "visual_type": "choropleth", "purpose": "district/SRO pendency map", "query": "/api/metrics/{id}/geo", "x": "district", "y": "value", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "pen.breakdown", "visual_type": "table", "purpose": "division / district / SRO / age / case", "query": "/api/metrics/{id}/breakdown", "x": "name", "y": "value", "series": None, "drill_action": "next_drill_level", "comparison_mode": None},
        {"visual_id": "pen.ageing", "visual_type": "histogram", "purpose": "age-bucket backlog histogram", "query": "/api/metrics/{id}/drivers", "x": "bucket", "y": "count", "series": None, "drill_action": "set_ageBucket", "comparison_mode": None},
        {"visual_id": "pen.heatmap", "visual_type": "heatmap", "purpose": "district × age bucket", "query": "/api/metrics/{id}/drivers", "x": "ageBucket", "y": "district", "series": None, "drill_action": "set_ageBucket", "comparison_mode": None},
        {"visual_id": "pen.funnel", "visual_type": "funnel", "purpose": "stage bottleneck", "query": "/api/metrics/{id}/drivers", "x": "stage", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "pen.waterfall", "visual_type": "waterfall", "purpose": "stage-duration components", "query": "/api/metrics/{id}/drivers", "x": "step", "y": "value", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "pen.distribution", "visual_type": "histogram", "purpose": "age / wait spread", "query": "/api/metrics/{id}/distribution", "x": "bucket", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "pen.drivers", "visual_type": "pareto", "purpose": "owner / team workload", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": "set_officer", "comparison_mode": None},
        {"visual_id": "pen.timeline", "visual_type": "timeline", "purpose": "case age timeline", "query": "/api/metrics/{id}/evidence", "x": "period", "y": "value", "series": None, "drill_action": "open_case", "comparison_mode": None},
        {"visual_id": "pen.exceptions", "visual_type": "table", "purpose": "SLA breach / preventive queue", "query": "/api/metrics/{id}/exceptions", "x": "id", "y": None, "series": None, "drill_action": "open_case", "comparison_mode": None},
        {"visual_id": "pen.evidence", "visual_type": "table", "purpose": "case timeline", "query": "/api/metrics/{id}/evidence", "x": "id", "y": None, "series": None, "drill_action": "open_case", "comparison_mode": None},
    ],
    "CIT": [
        {"visual_id": "cit.hero", "visual_type": "kpi", "purpose": "experience", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "cit.spark", "visual_type": "sparkline", "purpose": "in-hero sparkline", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value"], "drill_action": None, "comparison_mode": None},
        {"visual_id": "cit.trend", "visual_type": "line", "purpose": "CSAT / experience trend", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value"], "drill_action": None, "comparison_mode": None},
        {"visual_id": "cit.funnel", "visual_type": "funnel", "purpose": "journey drop-off", "query": "/api/metrics/{id}/drivers", "x": "stage", "y": "count", "series": None, "drill_action": "set_journeyStage", "comparison_mode": None},
        {"visual_id": "cit.sankey", "visual_type": "sankey", "purpose": "journey conversion Sankey", "query": "/api/metrics/{id}/drivers", "x": "stage", "y": "count", "series": None, "drill_action": "set_journeyStage", "comparison_mode": None},
        {"visual_id": "cit.languages", "visual_type": "donut", "purpose": "journey language mix", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "cit.geo", "visual_type": "choropleth", "purpose": "district grievance / CSAT proxy", "query": "/api/metrics/{id}/geo", "x": "district", "y": "value", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "cit.breakdown", "visual_type": "table", "purpose": "district / journey / stage", "query": "/api/metrics/{id}/breakdown", "x": "name", "y": "value", "series": None, "drill_action": "next_drill_level", "comparison_mode": None},
        {"visual_id": "cit.heatmap", "visual_type": "heatmap", "purpose": "stage × friction", "query": "/api/metrics/{id}/drivers", "x": "article", "y": "district", "series": None, "drill_action": "set_journeyStage", "comparison_mode": None},
        {"visual_id": "cit.pareto", "visual_type": "pareto", "purpose": "call / grievance drivers", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "cit.exceptions", "visual_type": "table", "purpose": "grievance themes", "query": "/api/metrics/{id}/exceptions", "x": "id", "y": None, "series": None, "drill_action": "open_case", "comparison_mode": None},
        {"visual_id": "cit.evidence", "visual_type": "table", "purpose": "journey evidence", "query": "/api/metrics/{id}/evidence", "x": "id", "y": None, "series": None, "drill_action": "open_case", "comparison_mode": None},
    ],
    "ASR": [
        {"visual_id": "asr.hero", "visual_type": "kpi", "purpose": "zone evidence", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "asr.geo", "visual_type": "choropleth", "purpose": "district divergence", "query": "/api/metrics/{id}/geo", "x": "district", "y": "value", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "asr.breakdown", "visual_type": "table", "purpose": "zone / comparable", "query": "/api/metrics/{id}/breakdown", "x": "name", "y": "value", "series": None, "drill_action": "next_drill_level", "comparison_mode": None},
        {"visual_id": "asr.scatter", "visual_type": "scatter", "purpose": "market vs ASR", "query": "/api/metrics/{id}/drivers", "x": "asr", "y": "market", "series": None, "drill_action": "open_zone", "comparison_mode": None},
        {"visual_id": "asr.exceptions", "visual_type": "table", "purpose": "revise-up queue", "query": "/api/metrics/{id}/exceptions", "x": "id", "y": None, "series": None, "drill_action": "open_zone", "comparison_mode": None},
        {"visual_id": "asr.evidence", "visual_type": "table", "purpose": "zone evidence", "query": "/api/metrics/{id}/evidence", "x": "id", "y": None, "series": None, "drill_action": "open_zone", "comparison_mode": None},
        {"visual_id": "asr.sim", "visual_type": "table", "purpose": "ASR revision simulation", "query": "/api/metrics/{id}/simulate", "x": None, "y": None, "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "asr.histogram", "visual_type": "histogram", "purpose": "ASR rate / confidence bands", "query": "/api/metrics/{id}/distribution", "x": "bucket", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
    ],
    "SYS": [
        {"visual_id": "sys.hero", "visual_type": "kpi", "purpose": "availability", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "sys.deps", "visual_type": "node_link", "purpose": "dependency / service map", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "sys.connectors", "visual_type": "stacked", "purpose": "connector status scorecard", "query": "/api/metrics/{id}/drivers", "x": "status", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "sys.exceptions", "visual_type": "table", "purpose": "incident queue", "query": "/api/metrics/{id}/exceptions", "x": "id", "y": None, "series": None, "drill_action": "open_case", "comparison_mode": None},
        {"visual_id": "sys.evidence", "visual_type": "table", "purpose": "connector evidence", "query": "/api/metrics/{id}/evidence", "x": "id", "y": None, "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "sys.lineage", "visual_type": "table", "purpose": "lineage chain", "query": "/api/metrics/{id}/lineage", "x": "step", "y": None, "series": None, "drill_action": None, "comparison_mode": None},
    ],
    "DQA": [
        {"visual_id": "dqa.hero", "visual_type": "kpi", "purpose": "quality score", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "dqa.geo", "visual_type": "choropleth", "purpose": "district missing-field heat", "query": "/api/metrics/{id}/geo", "x": "district", "y": "value", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "dqa.heatmap", "visual_type": "heatmap", "purpose": "district × missing fields", "query": "/api/metrics/{id}/drivers", "x": "article", "y": "district", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "dqa.pareto", "visual_type": "pareto", "purpose": "field completeness", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "dqa.exceptions", "visual_type": "table", "purpose": "connector / certification queue", "query": "/api/metrics/{id}/exceptions", "x": "id", "y": None, "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "dqa.lineage", "visual_type": "table", "purpose": "lineage chain", "query": "/api/metrics/{id}/lineage", "x": "source", "y": None, "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "dqa.evidence", "visual_type": "table", "purpose": "quality evidence", "query": "/api/metrics/{id}/evidence", "x": "id", "y": None, "series": None, "drill_action": None, "comparison_mode": None},
    ],
    "SRV": [
        {"visual_id": "srv.hero", "visual_type": "kpi", "purpose": "service KPI", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "srv.spark", "visual_type": "sparkline", "purpose": "in-hero sparkline", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value"], "drill_action": None, "comparison_mode": None},
        {"visual_id": "srv.trend", "visual_type": "line", "purpose": "P50/P90 wait or SLA trend", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value", "p50", "p90"], "drill_action": None, "comparison_mode": "prior_fy"},
        {"visual_id": "srv.geo", "visual_type": "choropleth", "purpose": "office geography", "query": "/api/metrics/{id}/geo", "x": "district", "y": "value", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "srv.breakdown", "visual_type": "table", "purpose": "SRO / service / case", "query": "/api/metrics/{id}/breakdown", "x": "name", "y": "value", "series": None, "drill_action": "next_drill_level", "comparison_mode": None},
        {"visual_id": "srv.boxplot", "visual_type": "range_bar", "purpose": "P50–P90 wait range by office", "query": "/api/metrics/{id}/drivers", "x": "name", "y": "p50", "series": None, "drill_action": "set_sro", "comparison_mode": "peer"},
        {"visual_id": "srv.histogram", "visual_type": "histogram", "purpose": "completion / wait histogram", "query": "/api/metrics/{id}/distribution", "x": "bucket", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "srv.waterfall", "visual_type": "waterfall", "purpose": "stage-duration components", "query": "/api/metrics/{id}/drivers", "x": "step", "y": "value", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "srv.funnel", "visual_type": "funnel", "purpose": "service process funnel", "query": "/api/metrics/{id}/drivers", "x": "stage", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "srv.heatmap", "visual_type": "heatmap", "purpose": "slot × weekday / counter utilisation", "query": "/api/metrics/{id}/drivers", "x": "article", "y": "district", "series": None, "drill_action": "set_slot", "comparison_mode": None},
        {"visual_id": "srv.pareto", "visual_type": "pareto", "purpose": "rejection reason Pareto", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "srv.sla_bullet", "visual_type": "bullet", "purpose": "SLA vs target bullet", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": None, "comparison_mode": "target"},
        {"visual_id": "srv.exceptions", "visual_type": "table", "purpose": "SLA / no-show / high-wait queue", "query": "/api/metrics/{id}/exceptions", "x": "id", "y": None, "series": None, "drill_action": "open_case", "comparison_mode": None},
        {"visual_id": "srv.evidence", "visual_type": "table", "purpose": "case / appointment evidence", "query": "/api/metrics/{id}/evidence", "x": "id", "y": None, "series": None, "drill_action": "open_case", "comparison_mode": None},
    ],
    "CAP": [
        {"visual_id": "cap.hero", "visual_type": "kpi", "purpose": "capacity", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "cap.spark", "visual_type": "sparkline", "purpose": "in-hero sparkline", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value"], "drill_action": None, "comparison_mode": None},
        {"visual_id": "cap.trend", "visual_type": "line", "purpose": "staffing / utilisation trend", "query": "/api/metrics/{id}/series", "x": "period", "y": "value", "series": ["value"], "drill_action": None, "comparison_mode": "prior_fy"},
        {"visual_id": "cap.geo", "visual_type": "choropleth", "purpose": "capacity gap map", "query": "/api/metrics/{id}/geo", "x": "district", "y": "value", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "cap.breakdown", "visual_type": "table", "purpose": "office comparison", "query": "/api/metrics/{id}/breakdown", "x": "name", "y": "value", "series": None, "drill_action": "next_drill_level", "comparison_mode": None},
        {"visual_id": "cap.boxplot", "visual_type": "range_bar", "purpose": "peer wait / util range", "query": "/api/metrics/{id}/drivers", "x": "name", "y": "p50", "series": None, "drill_action": "set_sro", "comparison_mode": "peer"},
        {"visual_id": "cap.heatmap", "visual_type": "heatmap", "purpose": "slot and counter utilisation", "query": "/api/metrics/{id}/drivers", "x": "article", "y": "district", "series": None, "drill_action": "set_slot", "comparison_mode": None},
        {"visual_id": "cap.drivers", "visual_type": "ranked_bar", "purpose": "demand vs capacity / workload", "query": "/api/metrics/{id}/drivers", "x": "driver", "y": "impact", "series": None, "drill_action": "set_sro", "comparison_mode": None},
        {"visual_id": "cap.gap", "visual_type": "diverging_bar", "purpose": "capacity gap polarity", "query": "/api/metrics/{id}/drivers", "x": "name", "y": "gap", "series": None, "drill_action": "set_sro", "comparison_mode": None},
        {"visual_id": "cap.funnel", "visual_type": "funnel", "purpose": "throughput funnel", "query": "/api/metrics/{id}/drivers", "x": "stage", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "cap.waterfall", "visual_type": "waterfall", "purpose": "wait vs utilisation components", "query": "/api/metrics/{id}/drivers", "x": "step", "y": "value", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "cap.distribution", "visual_type": "histogram", "purpose": "utilisation / wait spread", "query": "/api/metrics/{id}/distribution", "x": "bucket", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "cap.exceptions", "visual_type": "table", "purpose": "overloaded offices", "query": "/api/metrics/{id}/exceptions", "x": "id", "y": None, "series": None, "drill_action": "open_case", "comparison_mode": None},
        {"visual_id": "cap.evidence", "visual_type": "table", "purpose": "office evidence", "query": "/api/metrics/{id}/evidence", "x": "id", "y": None, "series": None, "drill_action": "open_case", "comparison_mode": None},
    ],
    "PAY": [
        {"visual_id": "pay.hero", "visual_type": "kpi", "purpose": "challan / recon", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "pay.geo", "visual_type": "choropleth", "purpose": "district recon proxy", "query": "/api/metrics/{id}/geo", "x": "district", "y": "value", "series": None, "drill_action": "set_district", "comparison_mode": None},
        {"visual_id": "pay.breakdown", "visual_type": "table", "purpose": "office recon", "query": "/api/metrics/{id}/breakdown", "x": "name", "y": "value", "series": None, "drill_action": "next_drill_level", "comparison_mode": None},
        {"visual_id": "pay.waterfall", "visual_type": "waterfall", "purpose": "challan / deface / bank", "query": "/api/metrics/{id}/drivers", "x": "step", "y": "value", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "pay.funnel", "visual_type": "funnel", "purpose": "challan → bank → defacement", "query": "/api/metrics/{id}/drivers", "x": "stage", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
        {"visual_id": "pay.exceptions", "visual_type": "table", "purpose": "paid-not-defaced / unmatched queue", "query": "/api/metrics/{id}/exceptions", "x": "id", "y": None, "series": None, "drill_action": "open_case", "comparison_mode": None},
        {"visual_id": "pay.evidence", "visual_type": "table", "purpose": "recon evidence", "query": "/api/metrics/{id}/evidence", "x": "id", "y": None, "series": None, "drill_action": None, "comparison_mode": None},
    ],
    "PEAK": [
        {"visual_id": "peak.hero", "visual_type": "kpi", "purpose": "seasonal peak", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "peak.bar", "visual_type": "bar", "purpose": "month mix", "query": "/api/executive/mis", "x": "month", "y": "count", "series": None, "drill_action": None, "comparison_mode": None},
    ],
    "SRO": [
        {"visual_id": "sro.hero", "visual_type": "kpi", "purpose": "office rank", "query": "/api/metrics/{id}/summary", "x": None, "y": "current_value", "series": None, "drill_action": "open_metric", "comparison_mode": None},
        {"visual_id": "sro.table", "visual_type": "table", "purpose": "top/bottom offices", "query": "/api/executive/mis", "x": "sro", "y": "value", "series": None, "drill_action": "set_sro", "comparison_mode": None},
        {"visual_id": "sro.boxplot", "visual_type": "range_bar", "purpose": "office wait / utilisation RangeBar (reuses CAP/SRV drivers)", "query": "/api/metrics/{id}/drivers", "x": "name", "y": "p50", "series": None, "drill_action": "set_sro", "comparison_mode": "peer"},
    ],
}


def _family(metric_id: str) -> str:
    if metric_id.startswith(("ZONE", "PEER", "AREA")):
        return "ASR"
    pre = metric_id.split("-")[0]
    return pre if pre in FAMILY_VISUALS else "REV"


def visuals_for(metric_id: str) -> list[dict]:
    out = []
    for spec in FAMILY_VISUALS[_family(metric_id)]:
        row = {
            **spec,
            "visual_id": f"{metric_id}:{spec['visual_id']}",
            "metric_id": metric_id,
            "title": spec["purpose"],
            "filters": "metric filter pack",
            "empty_state": EMPTY,
        }
        out.append(row)
    return out
