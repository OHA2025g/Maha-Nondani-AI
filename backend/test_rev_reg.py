"""Revenue / Registration helpers — descriptive only, no invented causation."""
from metric_registry import get_governed_metric, known_ids, modules_for
from rev_reg import (
    RECONCILE_NOTES,
    compare_pack,
    decompose_change,
    enrich_series,
    facts_kpis_from_aggregate,
    mask_transaction,
    mutation_funnel,
    scale_snap,
    waterfall_from_snap,
)
from semantic.drill import drill_for
from semantic.filters import filters_for
from semantic.visuals import visuals_for


SNAP = {
    "REV-01": 85.0, "REV-02": 12.0, "REV-03": 3.0, "REV-04": 8.0,
    "REV-05": 108.0, "REV-06": 100.0, "REV-07": 95.24, "REV-08": 90.0,
    "REV-09": 10.0, "REV-10": 133.33, "REV-11": 5.1, "REV-12": 0.45,
    "REG-01": 50, "REG-02": 20, "REG-08": 40, "REG-09": 30, "REG-14": 50,
}


def test_all_rev_reg_route_and_modules():
    ids = [i for i in known_ids() if i.startswith(("REV-", "REG-"))]
    assert len(ids) >= 13 + 18
    for mid in ids:
        rec = get_governed_metric(mid)
        assert rec["id"] == mid
        mods = modules_for(mid)
        assert "hero" in mods and "trend" in mods
        assert "waterfall" in mods and "evidence" in mods
        vis = {v["visual_type"] for v in visuals_for(mid)}
        assert "kpi" in vis and "line" in vis
        path = drill_for(mid)
        assert path[0] == "state"
        assert path[-1] == "transaction"
        assert "article" in path
        pack = filters_for(mid)
        assert "district" in pack["supported"]
        assert "article" in pack["supported"]


def test_waterfall_gross_to_net():
    rows = waterfall_from_snap(SNAP)
    ids = [r["id"] for r in rows]
    assert ids == ["REV-01", "REV-02", "REV-03", "REV-05", "REV-04", "REV-06"]
    assert rows[0]["kind"] == "add"
    assert rows[4]["kind"] == "sub"


def test_scale_snap_recomputes_achievement():
    scoped = [
        {"revenue_cr": 50, "target_cr": 100, "registrations": 10, "tier1": True},
        {"revenue_cr": 50, "target_cr": 100, "registrations": 10, "tier1": False},
    ]
    out = scale_snap(dict(SNAP), 0.5, scoped)
    assert out["REV-06"] == 50.0
    assert out["REV-08"] == 50.0
    assert out["REV-01"] == 42.5
    assert out["REG-05"] == 50.0
    assert out["REG-06"] == 50.0


def test_enrich_series_layers():
    series = enrich_series(
        [{"period": "Apr", "value": 10, "target": 12}, {"period": "May", "value": 10, "target": 12}],
        SNAP,
        "2025-26",
    )
    assert series[0]["cumulative"] == 10
    assert series[1]["cumulative"] == 20
    assert series[0]["prior"] is not None
    assert series[-1]["forecast"] == SNAP["REV-10"]
    assert series[0]["band_low"] is not None


def test_decompose_is_descriptive():
    factors = decompose_change(
        [{"revenue_cr": 80, "tier1": True, "registrations": 8}, {"revenue_cr": 20, "tier1": False, "registrations": 2}],
        SNAP,
        [{"period": "Jun", "value": 30}],
    )
    assert factors
    assert all(f["attribution"] == "descriptive" for f in factors)
    names = {f["factor"] for f in factors}
    assert "instrument_mix" in names
    assert "refund_effect" in names
    assert "seasonality" in names


def test_mask_transaction_hq_vs_jdr():
    row = {"id": "TX-1", "consideration": 12_000_000, "duty": 40, "fee": 5, "article": "Sale Deed", "district": "Pune"}
    hq = mask_transaction(row, "IGR-HQ")
    assert hq["consideration"] == 12_000_000
    assert hq["duty"] == 40
    jdr = mask_transaction(row, "JDR")
    assert jdr["consideration"] == "≥ ₹1 Cr"
    assert jdr["duty"] == "masked"
    assert "party" not in jdr


def test_compare_pack_modes():
    pack = compare_pack(
        current=100, snap=SNAP, fy="2025-26", compare_to="2024-25",
        target=120, forecast=133.33, state_value=200, peer={"name": "Nagpur", "value": 80},
    )
    assert "prior_period" in pack["modes"]
    assert pack["vs_target"]["delta"] == -20
    assert pack["peer"]["name"] == "Nagpur"
    assert pack["vs_state"]["delta"] == -100


def test_facts_overlay_only_reg_11_18():
    values = {"REG-11": 9, "REG-01": 99, "REV-06": 1, "REG-18": 2.5}
    out = facts_kpis_from_aggregate(values)
    assert out == {"REG-11": 9, "REG-18": 2.5}


def test_mutation_funnel():
    stages = mutation_funnel(SNAP)
    ids = [s["id"] for s in stages]
    assert ids[0] == "REG-08"
    assert "REG-01" in ids


def test_reconcile_notes_document_rounding():
    assert any("REV-06" in n for n in RECONCILE_NOTES)
    assert any("REG-01" in n for n in RECONCILE_NOTES)
