"""Semantic layer tests — dimensions, visuals, drills, contracts, format, status."""
from pathlib import Path

from metric_registry import get_governed_metric, is_known, known_ids
from semantic.contracts import (
    MetricBreakdownResponse,
    MetricCompareResponse,
    MetricDistributionResponse,
    MetricDriversResponse,
    MetricExceptionResponse,
    MetricEvidenceResponse,
    MetricGeoResponse,
    MetricLineageResponse,
    MetricSeriesResponse,
    MetricSummaryResponse,
)
from semantic.dimensions import DIMENSIONS
from semantic.drill import breakdown_dimension, drill_for
from semantic.filters import filters_for
from semantic.format_engine import format_en_in, format_value, token_for
from semantic.relations import EDGES, REL_TYPES, related_ids
from semantic.status_engine import (
    AT_RISK,
    CRITICAL,
    INSUFFICIENT,
    NOT_APPLICABLE,
    ON_TRACK,
    WATCH,
    metric_status,
)
from semantic.validate import validate_semantic
from semantic.visuals import VISUAL_TYPES, visuals_for


def test_semantic_validation_passes():
    issues = validate_semantic(set(known_ids()))
    assert issues == [], issues


def test_every_metric_references_valid_dimensions():
    known = set(DIMENSIONS)
    for mid in known_ids():
        filt = filters_for(mid)
        assert filt["supported"], mid
        assert "fy" in filt["required"] or "fy" in filt["supported"]
        for dim in filt["supported"] + filt["default"] + filt["required"]:
            assert dim in known, f"{mid} {dim}"
        rec = get_governed_metric(mid)
        assert rec["dimensions"] == filt["supported"]
        assert rec["filters"]["supported"] == filt["supported"]


def test_rev06_and_rsk01_filter_packs():
    rev = filters_for("REV-06")
    assert rev["supported"] == [
        "fy", "month", "division", "district", "sro", "article", "landType", "channel", "urbanRural",
    ]
    cit = filters_for("CIT-03")
    assert "channel" in cit["supported"] and "urbanRural" in cit["supported"]
    rsk = filters_for("RSK-01")
    for dim in ("fy", "division", "district", "sro", "riskBand", "riskReason", "article", "propertyType"):
        assert dim in rsk["supported"], dim


def test_every_visual_references_valid_metric_and_type():
    ids = set(known_ids())
    seen = set()
    for mid in ids:
        vis = visuals_for(mid)
        assert vis, mid
        for row in vis:
            assert row["metric_id"] in ids
            assert row["visual_type"] in VISUAL_TYPES
            assert row["visual_id"] not in seen
            seen.add(row["visual_id"])
            assert "/api/" in row["query"] or row["query"].startswith("/api")


REPO_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_ROOT = REPO_ROOT / "frontend"

# Registry visual_type → frontend primitive. A missing file must fail CI, not render blank.
PRIMITIVE_FILES = {
    "kpi": "src/components/kit.js",
    "area": "src/components/metric/MetricVisual.js",
    "line": "src/components/metric/MetricVisual.js",
    "bar": "src/components/metric/MetricVisual.js",
    "choropleth": "src/components/MaharashtraMap.js",
    "table": "src/components/kit.js",
    "network": "src/components/NetworkGraph.js",
    "funnel": "src/components/viz/Funnel.jsx",
    "pareto": "src/components/viz/Pareto.jsx",
    "scatter": "src/components/metric/MetricExperience.js",
    "histogram": "src/components/viz/Histogram.jsx",
    "waterfall": "src/components/viz/Waterfall.jsx",
    "stacked": "src/components/viz/StackedBar.jsx",
    "heatmap": "src/components/viz/MatrixHeatmap.jsx",
    "sparkline": "src/components/viz/SparkCell.jsx",
    "treemap": "src/components/viz/Treemap.jsx",
    "boxplot": "src/components/viz/RangeBar.jsx",
    "ranked_bar": "src/components/viz/RankedBar.jsx",
    "bullet": "src/components/viz/Bullet.jsx",
    "donut": "src/components/viz/Donut.jsx",
    "range_bar": "src/components/viz/RangeBar.jsx",
    "matrix_heatmap": "src/components/viz/MatrixHeatmap.jsx",
    "node_link": "src/components/viz/NodeLink.jsx",
    "timeline": "src/components/viz/Timeline.jsx",
    "diverging_bar": "src/components/viz/DivergingBar.jsx",
    "sankey": "src/components/viz/Sankey.jsx",
}


def test_visual_type_registry_points_at_existing_primitives():
    missing_keys = set(VISUAL_TYPES) - set(PRIMITIVE_FILES)
    assert not missing_keys, f"PRIMITIVE_FILES missing types: {sorted(missing_keys)}"
    extra = set(PRIMITIVE_FILES) - set(VISUAL_TYPES)
    assert not extra, f"PRIMITIVE_FILES has unknown types: {sorted(extra)}"
    for vtype, meta in VISUAL_TYPES.items():
        rel = meta.get("path")
        assert rel, f"{vtype} missing path"
        assert (REPO_ROOT / rel).is_file(), f"{vtype} path missing: {rel}"
        mapped = PRIMITIVE_FILES[vtype]
        assert (FRONTEND_ROOT / mapped).is_file(), f"{vtype} primitive missing: {mapped}"
        assert meta.get("component"), f"{vtype} missing component"


def test_every_metric_visual_maps_to_existing_primitive():
    for mid in known_ids():
        for row in visuals_for(mid):
            vtype = row["visual_type"]
            assert vtype in VISUAL_TYPES, f"{mid} unknown visual_type {vtype}"
            meta = VISUAL_TYPES[vtype]
            path = REPO_ROOT / meta["path"]
            assert path.is_file(), (
                f"{mid} visual {row['visual_id']} type {vtype} → missing {meta['path']}"
            )
            prim = FRONTEND_ROOT / PRIMITIVE_FILES[vtype]
            assert prim.is_file(), (
                f"{mid} visual {row['visual_id']} type {vtype} → missing primitive {PRIMITIVE_FILES[vtype]}"
            )


def test_every_drill_hierarchy_is_valid():
    for mid in known_ids():
        levels = drill_for(mid)
        assert levels[0] == "state", mid
        rec = get_governed_metric(mid)
        assert rec["drill_hierarchy"] == levels


def test_related_graph_uses_catalog_ids():
    ids = set(known_ids())
    for src, rel, dst in EDGES:
        assert rel in REL_TYPES
        assert src in ids, src
        assert dst in ids, dst
    related = related_ids("REV-06")
    assert "REV-05" in related
    assert "REV-04" in related
    rec = get_governed_metric("REV-06")
    assert "REV-05" in rec["related_metrics"]


def test_p7_family_related_chains():
    assert "REV-09" in related_ids("REV-08")
    assert "REV-08" in related_ids("REV-10")
    assert "REV-09" in related_ids("REV-10")
    assert "CIT-03" in related_ids("REG-08") or "CIT-05" in related_ids("REG-08")
    assert "SRV-10" in related_ids("REG-08")
    assert "CAP-02" in related_ids("SRV-04")
    assert "SRV-04" in related_ids("CAP-02")
    assert "PEN-07" in related_ids("PEN-01")
    assert "PEN-08" in related_ids("PEN-01")
    assert "SRV-07" in related_ids("CIT-05")
    assert "PAY-02" in related_ids("PAY-01")
    assert "PAY-01" in related_ids("PAY-02")
    sys_vis = [v["visual_type"] for v in get_governed_metric("SYS-01")["visuals"]]
    assert "node_link" in sys_vis
    assert "choropleth" not in sys_vis
    pen = get_governed_metric("PEN-07")
    assert "PEN-01" in pen["related_metrics"] or "PEN-08" in pen["related_metrics"]


def test_refund_funnel_stage_names():
    from ops import REFUND_STAGES, refund_stage_funnel
    rows = refund_stage_funnel([
        {"stage": "Intake"}, {"stage": "Scrutiny"}, {"stage": "Intake"},
    ])
    assert [r["stage"] for r in rows] == list(REFUND_STAGES)
    assert rows[0]["count"] == 2
    assert rows[0]["source_field"] == "refund_cases.stage"


def test_data_contracts_serialize():
    MetricSummaryResponse.model_validate({
        "metric": {"id": "REV-06", "unit": "₹ Cr"},
        "summary": {
            "value": 100.0, "current_value": 100.0, "target": 120.0,
            "variance": -20.0, "achievement": 83.3, "status": WATCH,
            "formatted": "₹100 Cr",
        },
        "scope": {"fy": "2025-26", "geoLevel": "state"},
        "period": "2025-26",
        "certification_status": "certified",
        "freshness": "Daily",
        "confidence": 0.78,
    }).model_dump()
    MetricSeriesResponse.model_validate({"metric_id": "REV-06", "series": [{"period": "Apr", "value": 1}]}).model_dump()
    MetricBreakdownResponse.model_validate({"metric_id": "REV-06", "dimension": "district", "rows": []}).model_dump()
    MetricGeoResponse.model_validate({"metric_id": "REV-06", "points": [{"name": "Pune", "value": 1}]}).model_dump()
    MetricDistributionResponse.model_validate({"metric_id": "RSK-01", "kind": "histogram", "buckets": []}).model_dump()
    MetricDriversResponse.model_validate({"metric_id": "REV-06", "drivers": [{"driver": "Sale", "impact": 1}]}).model_dump()
    MetricExceptionResponse.model_validate({"metric_id": "RSK-04", "exceptions": [], "count": 0}).model_dump()
    MetricEvidenceResponse.model_validate({"metric_id": "NW-01", "evidence": []}).model_dump()
    MetricLineageResponse.model_validate({"metric_id": "DQA-01", "formula": "x", "source_systems": ["districts_mart"]}).model_dump()
    MetricCompareResponse.model_validate({"metric_id": "REV-06", "current": {"fy": "2025-26", "value": 1}}).model_dump()


def test_formats_resolve():
    assert token_for("₹ Cr") == "inr_crore"
    assert token_for("₹ L") == "inr_lakh"
    assert token_for("%") == "percentage"
    assert token_for("per 1k") == "rate_per_1000"
    assert format_en_in(1234567) == "12,34,567"
    assert format_value(12.5, "₹ Cr") == "₹12.50 Cr"
    assert format_value(8.1, "%") == "8.1%"
    assert format_value(42, "count") == "42"
    assert format_value(3, "ratio") == "3.00"
    assert format_value(12, "min") == "12 min"
    assert format_value(4, "hours") == "4 h"
    assert format_value(2, "days") == "2 d"
    assert format_value(1.5, "per 1k") == "1.50 /1k"
    assert format_value(90, "score") == "90"
    assert format_value(None, "₹ Cr") == "—"
    rec = get_governed_metric("REV-06")
    assert rec["format_token"] == "inr_crore"


def test_peak_and_sys_drill_grain():
    peak = drill_for("PEAK-01")
    assert peak[-1] == "month"
    assert "week" not in peak
    assert "week" not in DIMENSIONS
    sys = drill_for("SYS-01")
    assert sys == ["state", "system"]
    pay = drill_for("PAY-01")
    assert pay[-1] == "defaceStatus"
    asr = drill_for("ZONE-02")
    assert asr[-1] in ("comparable", "zone", "property", "micro_market")
    assert "week" not in asr


def test_breakdown_dimension_follows_drill_path():
    assert breakdown_dimension("REV-06", "state") == "division"
    assert breakdown_dimension("REV-06", "sro") == "article"
    assert breakdown_dimension("RSK-04", "sro") == "riskBand"
    assert breakdown_dimension("PEN-01", "sro") == "ageBucket"
    assert breakdown_dimension("NW-01", "state") == "district"
    assert breakdown_dimension("RSK-04", "sro", {"riskBand": "High"}) == "case"


def test_status_engine_thresholds():
    assert metric_status(value=None, unit="%", direction="higher_is_better") == INSUFFICIENT
    assert metric_status(value=96, unit="%", direction="higher_is_better") == ON_TRACK
    assert metric_status(value=90, unit="%", direction="higher_is_better") == WATCH
    assert metric_status(value=75, unit="%", direction="higher_is_better") == AT_RISK
    assert metric_status(value=50, unit="%", direction="higher_is_better") == CRITICAL
    assert metric_status(value=5, unit="%", direction="lower_is_better") == ON_TRACK
    assert metric_status(value=25, unit="%", direction="lower_is_better") == AT_RISK
    assert metric_status(value=96, unit="₹ Cr", direction="higher_is_better", target=100) == ON_TRACK
    assert metric_status(value=80, unit="₹ Cr", direction="higher_is_better", target=100) == AT_RISK
    assert metric_status(value=8, unit="count", direction="lower_is_better", target=10) == ON_TRACK
    assert metric_status(value=12, unit="count", direction="lower_is_better", target=10) == AT_RISK
    assert metric_status(value=14, unit="count", direction="lower_is_better", target=10) == CRITICAL
    assert metric_status(value=12, unit="count", direction="context") == WATCH
    assert metric_status(value=1, unit="index", direction="higher_is_better", certified=False, experimental=True) == NOT_APPLICABLE
    rec = get_governed_metric("REV-06")
    assert is_known(rec["id"])
