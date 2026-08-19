#!/usr/bin/env python3
"""Export the unsigned pdf-dict-v2 proposal. Does not bump the live dictionary."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from config.pdf_dict_v2 import SIGNED, dictionary_status, v2_proposal_rows  # noqa: E402
from metrics import METRIC_VERSION  # noqa: E402

OUT_JSON = ROOT / "backend" / "config" / "pdf_dict_v2_proposal.json"
OUT_MD = ROOT / "docs" / "kpi-intelligence" / "PDF_DICT_V2_PROPOSAL.md"


def render_md(status: dict, rows: list[dict]) -> str:
    lines = [
        "# pdf-dict-v2 proposal (unsigned)",
        "",
        f"Live dictionary: **`{METRIC_VERSION}`**. Proposal version: **`{status['v2_version']}`**. Signed: **{status['v2_signed']}**.",
        "",
        "This file is a sign-off packet, not a catalog bump. Proposed IDs are **not** in `METRIC_CATALOG`.",
        "Formulas below are copied from existing collision senses (catalog vs MIS/dashboard). None are newly invented.",
        "",
        "## Gate",
        "",
        "1. Product signs this packet.",
        "2. Set `SIGNED = True` in `backend/config/pdf_dict_v2.py` only after a certify freeze for new IDs.",
        "3. Then add rows to `METRIC_CATALOG` (keep current IDs; add new IDs alongside).",
        "4. Do not rename PAY-01, REV-07, or other live keys in the same release.",
        "",
        "## Slots that need a new ID (if signed)",
        "",
        "| Current ID | Proposed ID | Status | Catalog sense | Conflicting sense |",
        "|------------|-------------|--------|---------------|-------------------|",
    ]
    for r in rows:
        cat = r.get("catalog_sense") or {}
        other = r.get("conflicting_sense") or {}
        pid = r.get("proposed_id") or "not allocated"
        lines.append(
            f"| {r['current_id']} | {pid} | {r['status']} | "
            f"{cat.get('meaning', '')} ({cat.get('unit', '')}) | "
            f"{other.get('meaning', '')} ({other.get('unit', '')}) |"
        )
    lines += [
        "",
        f"Named-but-not-allocated: `{', '.join(status['v2_named_but_not_allocated']) or 'none'}`.",
        "",
        "## PAY-06 note",
        "",
        "Collision text already names PAY-06 for MIS challan **amount** (₹ Cr). Catalog PAY-01 stays **count**.",
        "Until this packet is signed, `/api/metrics/PAY-06` must 404.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    if SIGNED:
        print("refusing export: SIGNED is True but live catalog bump is a separate change")
        return 1
    status = dictionary_status()
    rows = v2_proposal_rows()
    OUT_JSON.write_text(json.dumps({"status": status, "rows": rows}, indent=2) + "\n")
    OUT_MD.write_text(render_md(status, rows) + "\n")
    print("wrote", OUT_JSON, "and", OUT_MD, "rows", len(rows), "live", METRIC_VERSION)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
