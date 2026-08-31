"""Citizen Journey module dashboard registry tests."""
from cj_metric_registry import CJ_MODULES
from cj_module_registry import (
    get_cj_module,
    is_cj_module,
    list_cj_modules,
)


def test_all_modules_registered():
    assert len(list_cj_modules()) == 15
    for mid in CJ_MODULES:
        assert is_cj_module(mid)


def test_module_has_kpis_and_panels():
    m1 = get_cj_module("M1")
    assert m1["id"] == "M1"
    assert m1["kpi_count"] >= 5
    assert "kpi_strip" in m1["panels"]
    assert "CJ-KPI-057" in m1["featured_kpis"]
    assert m1["route"] == "/citizen"
    assert m1["experience_route"] == "/citizen"


def test_m4_digital_module():
    m4 = get_cj_module("M4")
    assert m4["name"] == CJ_MODULES["M4"]
    assert any(k["id"].startswith("CJ-KPI-0") for k in m4["kpis"])
    assert "search_breakdown" in m4["panels"] or "forms_breakdown" in m4["panels"]


def test_m15_governance_module():
    m15 = get_cj_module("M15")
    assert "registry" in m15["panels"]
    assert m15["route"] == "/citizen-journey/governance"
    assert m15["experience_route"] == "/citizen-journey/governance"


def test_m14_data_quality_module():
    m14 = get_cj_module("M14")
    assert m14["experience_route"] == "/citizen-journey/data-quality"
    assert "CJ-KPI-058" in m14["featured_kpis"]
    assert "dq_summary" in m14["panels"]
