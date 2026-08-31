"""Citizen Journey RBAC geo clamp — unit tests (no live Mongo)."""
import pytest

from cj_query import enforce_cj_scope
from metric_errors import UnauthorizedScope

HQ = {"role": "IGR-HQ", "division": None, "district": None}
DIG_PUNE = {"role": "DIG", "division": "Pune", "district": None}
JDR_PUNE = {"role": "JDR", "division": "Pune", "district": "Pune"}
SRO_PUNE = {"role": "SRO", "division": "Pune", "district": "Pune", "office": "Pune SRO 1"}


def test_hq_passes_foreign_district():
    out = enforce_cj_scope(HQ, {"district": "Nagpur", "fy": "2025-26"})
    assert out["district"] == "Nagpur"


def test_dig_clamps_missing_division():
    out = enforce_cj_scope(DIG_PUNE, {"fy": "2025-26"})
    assert out["division"] == "Pune"


def test_dig_rejects_foreign_division():
    with pytest.raises(UnauthorizedScope) as exc:
        enforce_cj_scope(DIG_PUNE, {"division": "Nagpur"})
    assert exc.value.code == "unauthorized_scope"


def test_jdr_clamps_district():
    out = enforce_cj_scope(JDR_PUNE, {"fy": "2025-26"})
    assert out["district"] == "Pune"
    assert out["division"] == "Pune"


def test_jdr_rejects_foreign_district():
    with pytest.raises(UnauthorizedScope) as exc:
        enforce_cj_scope(JDR_PUNE, {"district": "Nagpur"})
    assert exc.value.code == "unauthorized_scope"


def test_sro_rejects_foreign_district():
    with pytest.raises(UnauthorizedScope):
        enforce_cj_scope(SRO_PUNE, {"district": "Nagpur"})
