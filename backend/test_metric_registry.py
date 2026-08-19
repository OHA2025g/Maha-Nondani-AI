"""Unit tests for governed metric registry — no live server required."""
from metric_registry import get_governed_metric, is_known, known_ids, resolve_metric_id
from metric_validate import (
    dashboard_inventory_unresolved,
    frontend_dashboard_fields_unresolved,
    mis_ids_unresolved,
    validate_registry,
)


def test_catalog_size_and_required_ids():
    ids = set(known_ids())
    assert len(ids) >= 80
    for mid in ("REV-06", "REG-01", "PEN-01", "RSK-01", "NW-01", "CIT-01", "PAY-01", "SYS-01", "DQA-01"):
        assert mid in ids
    assert "PEAK-01" in ids
    assert "SRO-REV" in ids


def test_canonical_ids_are_unique():
    ids = known_ids()
    assert len(ids) == len(set(ids))


def test_aliases_do_not_rename_canonical():
    assert resolve_metric_id("REV-06", log_alias=False) == "REV-06"
    assert resolve_metric_id("net_revenue_cr", log_alias=False) == "REV-06"
    assert resolve_metric_id("Revenue Gap", log_alias=False) == "REV-08"
    rec = get_governed_metric("net_revenue_cr")
    assert rec["canonical_id"] == "REV-06"
    assert rec["alias_of"] == "REV-06"
    assert rec["name"]


def test_schema_fields_present():
    rec = get_governed_metric("REV-06")
    for key in (
        "id", "canonical_id", "aliases", "name", "short_name", "description",
        "business_question", "domain", "family", "module", "formula", "unit",
        "dimensions", "default_dimensions", "drill_hierarchy", "source_systems",
        "source_datasets", "refresh_frequency", "target_definition",
        "status_thresholds", "directionality", "primary_visual", "secondary_visuals",
        "owner", "technical_owner", "data_steward", "certification_status",
        "metric_version", "effective_from", "related_metrics", "driver_metrics",
        "dependent_metrics", "permissions", "pii_classification",
        "active", "experimental", "deprecated",
    ):
        assert key in rec, key


def test_mis_extras_are_experimental():
    assert is_known("PEAK-01")
    assert is_known("SRO-REV")
    rec = get_governed_metric("PEAK-01")
    assert rec["is_experimental"] is True
    assert rec["family"] == "PEAK"


def test_asr_family_not_forced_into_rev():
    rec = get_governed_metric("ZONE-02")
    assert rec["family"] == "ASR"
    assert rec["domain"] == "ZONE"


def test_page_modules_are_metric_aware():
    rev = get_governed_metric("REV-06")
    assert "trend" in rev["page_modules"]
    assert "geography" in rev["page_modules"]
    sysm = get_governed_metric("SYS-01")
    assert "geography" not in sysm["page_modules"]
    rsk = get_governed_metric("RSK-04")
    assert "exceptions" in rsk["page_modules"]


def test_registry_validation_passes():
    issues = validate_registry()
    assert issues == [], issues


def test_dashboard_inventory_resolves():
    missing = dashboard_inventory_unresolved()
    assert missing == [], missing


def test_mis_metrics_resolve():
    missing = mis_ids_unresolved()
    assert missing == [], missing


def test_dashboard_fields_resolve():
    missing = frontend_dashboard_fields_unresolved()
    assert missing == [], missing


def test_related_metrics_resolve():
    rec = get_governed_metric("REV-08")
    for mid in rec["related_metrics"]:
        assert is_known(mid), mid


def test_crosswalk_json_covers_catalog():
    from pathlib import Path
    import json
    path = Path(__file__).resolve().parent / "config" / "kpi_crosswalk.json"
    doc = json.loads(path.read_text())
    ids = {row["canonical_id"] for row in doc["canonical_metrics"]}
    assert ids == set(known_ids())
    assert doc["collisions"]
    assert doc["legacy_aliases"]
