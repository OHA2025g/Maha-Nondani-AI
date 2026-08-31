"""System / DQA overlays — descriptive only."""
from sys_dqa import facts_dqa_from_aggregate, lineage_chain, overlay_from_ops
from metric_registry import get_governed_metric, modules_for
from semantic.drill import drill_for


def test_sys_dqa_route():
    for mid in ("SYS-01", "SYS-05", "DQA-01", "DQA-07"):
        rec = get_governed_metric(mid)
        assert rec["id"] == mid
        mods = modules_for(mid)
        assert "hero" in mods and "lineage" in mods


def test_sys_dqa_drill():
    assert "system" in drill_for("SYS-01")
    dqa = drill_for("DQA-01")
    assert dqa[0] == "state" and "qualityDimension" in dqa


def test_overlay_incidents_and_connectors():
    snap = {"SYS-01": 99.4, "SYS-04": 45.0, "SYS-05": 2.0, "SYS-06": 98.2, "DQA-03": 70.0, "DQA-06": 40.0}
    connectors = [{"id": "gras", "name": "GRAS", "status": "certified-sandbox"}]
    incidents = [{"id": "INC-1", "mttr_min": 20}, {"id": "INC-2", "mttr_min": 40}]
    out = overlay_from_ops(snap, connectors, incidents)
    assert out["SYS-05"] == 2.0
    assert out["SYS-04"] == 30.0
    assert out["SYS-01"] == 99.4
    assert out["DQA-03"] == 92.0


def test_dqa07_only_from_facts():
    out = facts_dqa_from_aggregate({"DQA-07": 8.2, "DQA-01": 96})
    assert out == {"DQA-07": 8.2}


def test_quality_heatmap_is_field_by_district():
    from sys_dqa import quality_heatmap
    docs = [
        {"district": "Pune", "missing_fields": ["party_name", "article"]},
        {"district": "Pune", "missing_fields": ["party_name"]},
        {"district": "Nagpur", "missing_fields": ["consideration"]},
    ]
    districts = [{"name": "Pune"}, {"name": "Nagpur"}]
    rows = quality_heatmap(districts, docs)
    assert any(r["district"] == "Pune" and r["article"] == "party_name" and r["value"] == 2 for r in rows)
    assert any(r["district"] == "Nagpur" and r["qualityDimension"] == "consideration" for r in rows)
    assert not any(r.get("article") == "Missing fields" for r in rows)


def test_lineage_chain_order():
    chain = lineage_chain({"id": "DQA-01", "formula": "x", "source_datasets": ["facts"], "source_systems": ["i-SARITA"]}, [], "abc")
    steps = [c["step"] for c in chain]
    assert steps == ["Metric", "Formula", "Dataset", "Transformation", "Source system", "Record"]
    assert chain[-1]["value"] == "abc"
