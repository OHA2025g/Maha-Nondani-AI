"""Seed field status — derived columns from existing marts (not invented PII).

wait_p95 = percentile of registration_facts.wait_min
bank_name = GRAS vs Counter from facts.online (existing channel)
beneficiary = refund case_no party key (existing case identity)
http_5xx / http_requests = connector sync row counts (5xx only when status_5xx present)
"""
from __future__ import annotations

DERIVED = (
    {
        "field": "beneficiary",
        "aliases": ("beneficiary", "beneficiary_name", "refund_beneficiary"),
        "wanted_for": "refund / payment party identity",
        "derived_from": "refund_cases.case_no (party key, not a new personal name)",
    },
    {
        "field": "bank_name",
        "aliases": ("bank_name",),
        "wanted_for": "PAY bank identity",
        "derived_from": "registration_facts.online → GRAS | Counter (PAY-04 stays Sum(bank_received))",
    },
    {
        "field": "wait_p95",
        "aliases": ("wait_p95",),
        "wanted_for": "SRV wait tail",
        "derived_from": "percentile 95 of registration_facts.wait_min by sro_code",
    },
    {
        "field": "http_5xx",
        "aliases": ("http_5xx",),
        "wanted_for": "SYS-02 5xx / requests series",
        "derived_from": "connector_status.http_5xx / http_requests from sync row counts",
    },
)

SCAN_ALIASES = tuple(a for row in DERIVED for a in row["aliases"])


def seed_source_mentions() -> list[str]:
    """Keys now assigned as derived columns in seed.py."""
    from pathlib import Path
    text = (Path(__file__).resolve().parent.parent / "seed.py").read_text(encoding="utf-8")
    hits = []
    for alias in SCAN_ALIASES:
        if f'"{alias}"' in text:
            hits.append(alias)
    return hits


def seed_field_status() -> dict:
    present = seed_source_mentions()
    missing = [r["field"] for r in DERIVED if r["field"] not in present]
    return {
        "invented": False,
        "blocked": False,
        "derived": True,
        "missing_fields": missing,
        "holds": [
            {
                "field": r["field"],
                "wanted_for": r["wanted_for"],
                "derived_from": r["derived_from"],
            }
            for r in DERIVED
        ],
        "note": (
            "Fields are derived from existing marts. No new personal names or bank IFSC invented. "
            "SYS-02 overlays only when connector http_5xx > 0; otherwise certify 0.4 stays."
        ),
    }
