# pdf-dict-v2 (signed)

Live dictionary: **`pdf-dict-v1` catalog rows** plus **PAY-06** in `EXTRA_CATALOG`. Proposal version: **`pdf-dict-v2`**. Signed: **True**.

PAY-01 is **not** renamed. PAY-06 is MIS challan **amount** (`_cr(challan)`, ₹ Cr). Other collision slots stay unallocated until they have a named ID.

## Gate (completed for PAY-06)

1. Product requested allocation (2026-08-19).
2. `SIGNED = True` in `backend/config/pdf_dict_v2.py`.
3. PAY-06 added to `EXTRA_CATALOG` (not `metrics.py`).
4. Certify freeze of new IDs: PAY-06 is uncertified overlay; freeze HQ snapshot after seed backfill.

## Slots

| Current ID | Proposed ID | Status |
|------------|-------------|--------|
| PAY-01 | PAY-06 | allocated |
| PEN-07, ZONE-02, CAP-07, CIT-06, PEER-03, NW-03 | not allocated | named_not_allocated |

`GET /api/metrics/PAY-06` returns the MIS challan amount. `GET /api/metrics/PAY-01` remains count.
