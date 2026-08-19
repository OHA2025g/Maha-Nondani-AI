"""Workspace + MIS tiles keep catalog IDs; collisions stay in CROSSWALK."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _load_audit():
    path = ROOT / "scripts" / "audit_workspace_tiles.py"
    spec = importlib.util.spec_from_file_location("audit_workspace_tiles", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_workspace_and_mis_tiles_are_known_catalog_ids():
    audit = _load_audit()
    rows = audit.tile_rows()
    assert rows
    assert audit.issues(rows) == []
    assert all(r["href"] == f"/metrics/{r['metric_id']}" for r in rows)


def test_pay01_id_not_renamed_on_workspace_or_mis():
    rows = _load_audit().tile_rows()
    pay = [r for r in rows if r["metric_id"] == "PAY-01"]
    assert pay
    assert {r["surface"] for r in pay} >= {"workspace", "mis"}
    assert all(r.get("collision_status") == "governed_conflict" for r in pay)


def test_collision_ids_on_tiles_match_crosswalk():
    from config.kpi_governance import COLLISIONS

    rows = _load_audit().tile_rows()
    used = {r["metric_id"] for r in rows}
    collision_ids = {c["id"] for c in COLLISIONS}
    on_tiles = used & collision_ids
    assert "PAY-01" in on_tiles
    assert "REV-07" in on_tiles
    for mid in on_tiles:
        meta = next(r for r in rows if r["metric_id"] == mid)
        assert meta.get("collision_status")
        assert meta.get("href") == f"/metrics/{mid}"
