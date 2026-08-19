"""SRO code and MIS label resolve to the same office."""
from sro_scope import office_for_token, sro_mongo_or, sro_option_rows, sro_tokens


OFFICES = [
    {"code": "PUN-019", "name": "Pune SRO 1", "district": "Pune"},
    {"code": "PUN-021", "name": "Pune SRO 2", "district": "Pune"},
]


def test_sro_tokens_map_label_and_code():
    assert set(sro_tokens(OFFICES, "Pune SRO 1")) == {"Pune SRO 1", "PUN-019"}
    assert set(sro_tokens(OFFICES, "PUN-021")) == {"PUN-021", "Pune SRO 2"}
    assert office_for_token(OFFICES, "Pune SRO 1")["code"] == "PUN-019"


def test_haveli_demo_office_maps_to_pune_sro_1():
    assert office_for_token(OFFICES, "Haveli No. 1, Pune")["code"] == "PUN-019"
    assert "Pune SRO 1" in sro_tokens(OFFICES, "Haveli No. 1, Pune")


def test_sro_mongo_or_covers_both_fields():
    clause = sro_mongo_or(sro_tokens(OFFICES, "Pune SRO 1"))
    assert "$or" in clause
    opts = sro_option_rows(OFFICES)
    assert opts[0]["value"] in {"PUN-019", "PUN-021"}
    assert "PUN-" in opts[0]["label"]
