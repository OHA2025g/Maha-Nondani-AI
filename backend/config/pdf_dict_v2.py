"""pdf-dict-v2 — signed allocation of PAY-06. Live catalog IDs stay; PAY-01 is not renamed.

Proposed IDs other than PAY-06 remain unallocated until they have a named ID.
Formulas cite existing collision senses only.
"""
from __future__ import annotations

from config.kpi_governance import COLLISIONS

SIGNED = True
PROPOSAL_VERSION = "pdf-dict-v2"
LIVE_VERSION = "pdf-dict-v2"


def _named_future_id(raw: str | None) -> str | None:
    text = (raw or "").strip()
    if not text or text.lower() == "not allocated":
        return None
    token = text.split()[0]
    if token.endswith(")") or "-" not in token:
        return None
    return token.rstrip(",")


def v2_proposal_rows() -> list[dict]:
    rows = []
    for c in COLLISIONS:
        if not c.get("new_id_required"):
            continue
        raw = c.get("proposed_future_id") or "not allocated"
        named = _named_future_id(raw)
        senses = c.get("senses") or []
        allocated = bool(SIGNED and named)
        rows.append({
            "current_id": c["id"],
            "proposed_id": named,
            "proposed_id_note": raw,
            "status": "allocated" if allocated else "unsigned_not_allocated" if not SIGNED else "named_not_allocated",
            "collision_status": c.get("status"),
            "canonical_decision": c.get("canonical_decision"),
            "catalog_sense": senses[0] if senses else None,
            "conflicting_sense": senses[1] if len(senses) > 1 else None,
            "activate_in_catalog": allocated,
        })
    return rows


def named_proposed_ids() -> frozenset[str]:
    return frozenset(r["proposed_id"] for r in v2_proposal_rows() if r.get("proposed_id"))


def allocated_ids() -> frozenset[str]:
    return frozenset(r["proposed_id"] for r in v2_proposal_rows() if r.get("activate_in_catalog") and r.get("proposed_id"))


def dictionary_status() -> dict:
    rows = v2_proposal_rows()
    allocated = sorted(allocated_ids())
    return {
        "live": LIVE_VERSION if SIGNED else "pdf-dict-v1",
        "v2_signed": SIGNED,
        "v2_version": PROPOSAL_VERSION,
        "v2_new_id_required": len(rows),
        "v2_named_but_not_allocated": sorted(named_proposed_ids() - allocated_ids()),
        "v2_allocated": allocated,
        "note": (
            "pdf-dict-v2 is signed. PAY-01 stays Challans Generated (count). "
            "PAY-06 is the MIS challan amount (₹ Cr) from _cr(challan). "
            "Other collision slots stay unallocated until they have a named ID."
            if SIGNED else
            "pdf-dict-v2 is unsigned. Live IDs stay pdf-dict-v1. "
            "Do not add proposed IDs to the catalog until product sign-off and a certify freeze."
        ),
    }


def leaked_into_known(known: set[str]) -> list[str]:
    """Proposed IDs must not appear in the live known-id set while unsigned."""
    if SIGNED:
        extra = named_proposed_ids() - allocated_ids()
        return sorted(extra & set(known or ()))
    return sorted(named_proposed_ids() & set(known or ()))
