"""Risk / Network helpers — descriptive only; analytics.risk/fraud formulas reused."""
from metric_registry import get_governed_metric, known_ids, modules_for
from risk_net import (
    RECONCILE_NOTES,
    band_for_score,
    centrality_ranking,
    comparables_for_case,
    explainability,
    facts_rsk_from_aggregate,
    filter_risk_cases,
    investigative_pack,
    leakage_waterfall,
    mask_network,
    mask_risk_case,
    overlay_from_cases,
    overlay_from_networks,
    project_network_transactions,
    reason_heatmap,
    network_heatmap,
    recovery_pipeline,
    review_queue,
    risk_funnel,
    score_histogram,
    transaction_rows,
    validate_review_decision,
)
from semantic.drill import drill_for
from semantic.filters import filters_for
from semantic.visuals import visuals_for


CASES = [
    {"id": "a", "case_no": "UVR-1", "district": "Pune", "sro": "H1", "risk_score": 88, "status": "Open", "primary_reason": "ASR-Market Divergence", "exposure_lakh": 40, "assignee": "Asha"},
    {"id": "b", "case_no": "UVR-2", "district": "Pune", "sro": "H1", "risk_score": 62, "status": "Confirmed", "primary_reason": "Below Peer P5", "exposure_lakh": 60, "assignee": "Asha"},
    {"id": "c", "case_no": "UVR-3", "district": "Nagpur", "sro": "N1", "risk_score": 81, "status": "Cleared", "primary_reason": "ASR-Market Divergence", "exposure_lakh": 10, "assignee": "Ravi"},
]

NETS = [
    {
        "network_id": "NET-1", "name": "Pune Cluster", "district": "Pune", "severity": "Critical",
        "risk_score": 90, "exposure_lakh": 200, "status": "Lead", "cycle_count": 2,
        "nodes": [
            {"id": "P1", "label": "Ramesh", "type": "party", "risk": 80},
            {"id": "PR1", "label": "Plot-9", "type": "property", "risk": 40},
        ],
        "edges": [
            {"source": "P1", "target": "PR1", "type": "transacted"},
            {"source": "P1", "target": "P1", "type": "shared-identifier"},
        ],
    },
    {"network_id": "NET-2", "name": "Nagpur Cluster", "district": "Nagpur", "severity": "Medium", "risk_score": 55, "exposure_lakh": 50, "status": "Referred", "nodes": [], "edges": []},
]


def test_all_rsk_nw_route_and_modules():
    ids = [i for i in known_ids() if i.startswith(("RSK-", "NW-"))]
    assert len(ids) >= 15 + 10
    for mid in ids:
        rec = get_governed_metric(mid)
        assert rec["id"] == mid
        mods = modules_for(mid)
        assert "hero" in mods and "exceptions" in mods and "evidence" in mods
        vis = {v["visual_type"] for v in visuals_for(mid)}
        assert "kpi" in vis
        path = drill_for(mid)
        assert path[0] == "state"
        pack = filters_for(mid)
        assert "district" in pack["supported"]


def test_rsk_nw_drill_paths():
    rsk = drill_for("RSK-01")
    assert rsk[-2] == "riskBand" and rsk[-1] == "case"
    nw = drill_for("NW-01")
    assert nw == ["state", "district", "network", "entity", "relationship", "transaction", "evidence"]


def test_heatmap_columns_are_reason_and_severity():
    districts = [{"name": "Pune"}]
    reasons = reason_heatmap(districts, CASES)
    assert reasons
    assert all("riskReason" in r for r in reasons)
    nets = network_heatmap(districts, [{"district": "Pune", "severity": "High"}])
    assert {r.get("severity") for r in nets} & {"All", "High"}


def test_overlay_uses_risk_score_not_screened():
    snap = {"RSK-01": 120, "RSK-02": 42, "RSK-04": 0, "RSK-05": 41, "RSK-06": 26, "RSK-08": 19, "RSK-03": 20}
    districts = [{"name": "Pune", "risk_index": 20}, {"name": "Nagpur", "risk_index": 30}]
    out = overlay_from_cases(snap, CASES, districts)
    assert out["RSK-01"] == 3
    assert out["RSK-04"] == 2
    assert out["RSK-06"] == 1
    assert out["RSK-02"] == 1.1
    assert out["RSK-03"] == 25.0
    assert out["RSK-05"] == 0.0
    assert out["RSK-08"] == 50.0


def test_overlay_skips_dashboard_network_aliases():
    snap = {"NW-01": 8, "NW-02": 2, "NW-03": 24, "NW-05": 7, "NW-06": 3, "NW-07": 18.6, "NW-08": 5}
    out = overlay_from_networks(snap, NETS)
    assert out["NW-01"] == 2
    assert out["NW-02"] == 1
    assert out["NW-07"] == 2.5
    assert out["NW-08"] == 1
    assert out["NW-03"] == 24
    assert out["NW-05"] == 7
    assert out["NW-06"] == 3


def test_facts_overlay_skips_rsk01():
    values = {"RSK-01": 99, "RSK-12": 4, "RSK-13": 2, "RSK-15": 0.3}
    out = facts_rsk_from_aggregate(values)
    assert "RSK-01" not in out
    assert out["RSK-12"] == 4


def test_funnel_omits_screened_constant():
    rows = risk_funnel(CASES)
    stages = [r["stage"] for r in rows]
    assert "Transactions Screened" not in stages
    assert "Confirmed Leakage" not in stages
    assert rows[0]["count"] == 3
    assert rows[1]["count"] == 2
    assert any("official status" in s for s in stages)


def test_histogram_omits_empty_buckets():
    hist = score_histogram(CASES)
    assert hist
    assert all(r["count"] > 0 for r in hist)
    assert sum(r["count"] for r in hist) == 3


def test_leakage_shares_sum_to_exposure():
    rows = leakage_waterfall(CASES)
    total = sum(c["exposure_lakh"] for c in CASES)
    assert rows[-1]["value"] == round(total, 1)
    assert rows[0]["value"] == round(total * 0.42, 1)


def test_recovery_matches_wave_share():
    rec = recovery_pipeline(CASES)
    assert rec["confirmed_cases"] == 1
    assert rec["recovered_lakh"] == round(60 * 0.35, 1)


def test_mask_non_hq():
    hq = mask_risk_case(CASES[0], "IGR-HQ")
    assert hq["assignee"] == "Asha"
    jdr = mask_risk_case(CASES[0], "JDR")
    assert jdr["assignee"] == "masked"
    net = mask_network(NETS[0], "JDR")
    assert net["nodes"][0]["label"] == "masked"


def test_review_queue_requires_human():
    rows = review_queue(CASES, metric_id="RSK-04")
    assert all(r["human_review_required"] for r in rows)
    assert all(r["score"] >= 80 for r in rows)


def test_band_for_score():
    assert band_for_score(80) == "High"
    assert band_for_score(50) == "Medium"
    assert band_for_score(10) == "Low"


def test_filter_risk_band():
    out = filter_risk_cases(CASES, {"riskBand": "High"})
    assert len(out) == 2


def test_reconcile_notes_document_screened_and_score_field():
    blob = " ".join(RECONCILE_NOTES)
    assert "1,250,000" in blob or "1250000" in blob or "screened" in blob
    assert "risk_score" in blob
    assert "RSK-01" in blob


def test_explainability_has_admin_fields():
    exp = explainability(CASES[0])
    assert exp["model_version"] == "risk-rules-v1.2"
    assert exp["risk_band"] == "High"
    assert exp["rule_hits"][0]["hit"] is True
    assert exp["comparables"][0]["id"] == "CMP-1"
    assert "allegation" in exp["disclaimer"].lower() or "finding" in exp["disclaimer"].lower()


def test_comparables_match_case_detail_formula():
    comps = comparables_for_case({"asr_rate": 200})
    assert comps[0]["rate"] == 190
    assert comps[1]["rate"] == 210


def test_centrality_is_degree_not_invented():
    ranks = centrality_ranking(NETS[0])
    p1 = next(r for r in ranks if r["id"] == "P1")
    assert p1["degree"] == 3


def test_reconcile_notes_mention_network_transactions():
    blob = " ".join(RECONCILE_NOTES)
    assert "network_transactions" in blob
    assert "beneficiary" in blob.lower() or "invented" in blob.lower()


def test_transaction_rows_from_edges():
    rows = transaction_rows(NETS[0])
    assert len(rows) == 1
    assert rows[0]["kind"] == "transaction"


def test_network_transactions_projected_from_edges_without_invented_fields():
    docs = project_network_transactions(NETS)
    assert len(docs) == 1
    doc = docs[0]
    assert doc["network_id"] == "NET-1"
    assert doc["source"] == "P1" and doc["target"] == "PR1"
    assert doc["type"] == "transacted"
    assert "amount" not in doc and "beneficiary" not in doc and "deed" not in doc
    rows = transaction_rows(NETS[0], txns=docs)
    assert len(rows) == 1
    assert rows[0]["attribution"] == "projected_from_edge"
    empty = transaction_rows(NETS[0], txns=[])
    assert len(empty) == 1
    assert empty[0]["attribution"] == "descriptive"


def test_investigative_pack_masks_parties():
    hq = investigative_pack(NETS[0], "IGR-HQ")
    assert hq["parties"][0]["label"] == "Ramesh"
    assert hq["payments"] == []
    jdr = investigative_pack(NETS[0], "JDR")
    assert jdr["parties"][0]["label"] == "masked"
    assert jdr["masked"] is True


def test_review_decision_requires_reason_and_override():
    assert validate_review_decision("guilty", "x", None)
    assert validate_review_decision("confirmed", "", None)
    assert validate_review_decision("override", "ok", None)
    assert validate_review_decision("requires_review", "triage", None) is None
    assert validate_review_decision("confirmed", "official status", None) is None
    assert validate_review_decision("override", "ok", "peer review") is None
