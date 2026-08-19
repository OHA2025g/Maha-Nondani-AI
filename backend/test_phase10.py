"""Phase 10 hardening — clickability, URL state."""
import importlib.util
from pathlib import Path

from metric_errors import InvalidFilter
from metric_query import parse_metric_query

ROOT = Path(__file__).resolve().parent


def _load_audit():
    path = ROOT / "scripts" / "audit_kpi_clickability.py"
    spec = importlib.util.spec_from_file_location("audit_kpi_clickability", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_all_kpi_cards_are_clickable():
    rows = _load_audit().scan()
    assert rows, "no KpiCards found"
    missing = [r for r in rows if not r["clickable"]]
    assert not missing, missing


def test_url_filters_round_trip():
    q = parse_metric_query("REV-06", {
        "fy": "2025-26", "district": "Pune", "compare_to": "2024-25",
        "article": "Sale Deed", "dimension": "district",
    })
    assert q.fy == "2025-26"
    assert q.district == "Pune"
    assert q.compare_to == "2024-25"
    assert q.article == "Sale Deed"
    assert q.dimension == "district"


def test_unsupported_filter_rejected():
    try:
        parse_metric_query("SYS-01", {"channel": "Online"})
        assert False, "expected invalid_filter"
    except InvalidFilter:
        pass


def test_clickability_script_exists():
    assert (ROOT / "scripts" / "audit_kpi_clickability.py").exists()
