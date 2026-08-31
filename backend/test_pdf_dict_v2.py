"""Signed pdf-dict-v2 allocates PAY-06; PAY-01 stays count."""
from config.pdf_dict_v2 import SIGNED, allocated_ids, dictionary_status, leaked_into_known, v2_proposal_rows
from metric_registry import get_governed_metric, is_known, known_ids


def test_v2_signed_and_pay06_allocated():
    assert SIGNED is True
    status = dictionary_status()
    assert status["v2_signed"] is True
    assert status["live"] == "pdf-dict-v2"
    assert "PAY-06" in allocated_ids()
    assert is_known("PAY-06") is True
    rec = get_governed_metric("PAY-06")
    assert rec["unit"] == "₹ Cr"
    assert rec["formula"] == "_cr(challan)"
    pay01 = get_governed_metric("PAY-01")
    assert pay01["unit"] == "count"
    assert pay01["formula"] == "Count(challans)"


def test_unsigned_slots_do_not_leak():
    assert leaked_into_known(set(known_ids())) == []
    rows = v2_proposal_rows()
    pay = next(r for r in rows if r["current_id"] == "PAY-01")
    assert pay["activate_in_catalog"] is True
    assert pay["status"] == "allocated"
    others = [r for r in rows if r["current_id"] != "PAY-01"]
    assert all(r["activate_in_catalog"] is False for r in others)


def test_live_visuals_skip_unallocated_v2_ids():
    """Item 99 — unallocated proposed IDs must not appear in live registry/visual families."""
    from config.pdf_dict_v2 import allocated_ids, named_proposed_ids
    from semantic.visuals import FAMILY_VISUALS
    pending = named_proposed_ids() - allocated_ids()
    blob = " ".join(str(FAMILY_VISUALS))
    for mid in pending:
        assert mid not in known_ids()
        assert mid not in blob
