"""HQ DIG perspective may pick a division; native DIG cannot."""
from __future__ import annotations

from rbac import ParsedPerspective, effective_scope, USER_JURISDICTION, hq_district_preview_scope, hq_sro_preview_scope

HQ = {"email": "admin@maha-nondani.gov.in", "role": "IGR-HQ"}
NAGPUR_DIG = {"email": "dig.nagpur@maha-nondani.gov.in", "role": "DIG"}
PUNE_JDR = {"email": "jdr@maha-nondani.gov.in", "role": "JDR"}
PUNE_SRO = {"email": "sro@maha-nondani.gov.in", "role": "SRO"}


def test_hq_dig_defaults_to_pune():
    assert effective_scope(HQ, "DIG")["division"] == "Pune"


def test_hq_dig_preview_nagpur():
    scope = effective_scope(HQ, "DIG", preview_division="Nagpur")
    assert scope["role"] == "DIG"
    assert scope["division"] == "Nagpur"


def test_native_dig_ignores_preview_header():
    scope = effective_scope(NAGPUR_DIG, "DIG", preview_division="Pune")
    assert scope["division"] == USER_JURISDICTION["dig.nagpur@maha-nondani.gov.in"]["division"]


def test_parsed_perspective_carries_division():
    scope = effective_scope(HQ, ParsedPerspective("DIG", "Nagpur"))
    assert scope["division"] == "Nagpur"


def test_hq_jdr_preview_nagpur():
    scope = effective_scope(HQ, "JDR", preview_district="Nagpur")
    assert scope["role"] == "JDR"
    assert scope["district"] == "Nagpur"
    assert scope["division"] == "Nagpur"


def test_hq_sro_preview_nagpur_office():
    scope = effective_scope(HQ, ParsedPerspective("SRO", None, "Nagpur", "Nagpur SRO 1"))
    assert scope["role"] == "SRO"
    assert scope["district"] == "Nagpur"
    assert scope["office"] == "Nagpur SRO 1"


def test_native_jdr_ignores_preview_district():
    scope = effective_scope(PUNE_JDR, "JDR", preview_district="Nagpur")
    assert scope["district"] == USER_JURISDICTION["jdr@maha-nondani.gov.in"]["district"]


def test_native_sro_ignores_preview_office():
    scope = effective_scope(PUNE_SRO, "SRO", preview_district="Nagpur", preview_office="Nagpur SRO 1")
    assert scope["office"] == USER_JURISDICTION["sro@maha-nondani.gov.in"]["office"]


def test_hq_district_query_preview():
    scope = hq_district_preview_scope(HQ, "Nagpur")
    assert scope["role"] == "JDR"
    assert scope["district"] == "Nagpur"
    assert scope["division"] == "Nagpur"
    assert hq_district_preview_scope(PUNE_JDR, "Nagpur") is None


def test_hq_sro_query_preview():
    scope = hq_sro_preview_scope(HQ, "Nagpur", "Nagpur SRO 1")
    assert scope["role"] == "SRO"
    assert scope["district"] == "Nagpur"
    assert scope["office"] == "Nagpur SRO 1"
    assert hq_sro_preview_scope(PUNE_SRO, "Nagpur", "Nagpur SRO 1") is None


if __name__ == "__main__":
    test_hq_dig_defaults_to_pune()
    test_hq_dig_preview_nagpur()
    test_native_dig_ignores_preview_header()
    test_parsed_perspective_carries_division()
    test_hq_jdr_preview_nagpur()
    test_hq_sro_preview_nagpur_office()
    test_native_jdr_ignores_preview_district()
    test_native_sro_ignores_preview_office()
    test_hq_district_query_preview()
    test_hq_sro_query_preview()
    print("rbac-perspective PASS")
