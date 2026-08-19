"""Derived seed fields — not invented PII."""
from config.seed_field_hold import SCAN_ALIASES, seed_field_status, seed_source_mentions
from sys_dqa import overlay_from_ops


def test_seed_py_assigns_derived_keys():
    hits = seed_source_mentions()
    assert "beneficiary" in hits
    assert "wait_p95" in hits
    assert "http_5xx" in hits
    assert "bank_name" in hits
    assert "beneficiary" in SCAN_ALIASES


def test_seed_field_status_unblocked_derived():
    st = seed_field_status()
    assert st["invented"] is False
    assert st["blocked"] is False
    assert st["derived"] is True
    assert st["missing_fields"] == []


def test_sys02_overlaid_only_when_5xx_positive():
    snap = {"SYS-01": 99.4, "SYS-02": 0.4, "SYS-05": 2.0}
    out = overlay_from_ops(snap, [{"id": "gras", "name": "GRAS", "status": "live"}], [{"id": "INC-1", "mttr_min": 10}])
    assert out["SYS-02"] == 0.4
    with_err = overlay_from_ops(
        snap,
        [{"id": "gras", "http_requests": 1000, "http_5xx": 5, "status": "live"}],
        [],
    )
    assert with_err["SYS-02"] == 0.5
