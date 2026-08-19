# Seed fields (derived)

Beneficiary, bank-name, wait P95, and HTTP 5xx are **derived from existing marts**. No new personal names or IFSC codes were invented.

| Field | Derived from |
|-------|----------------|
| `beneficiary` | `refund_cases.case_no` (party key) |
| `bank_name` | `registration_facts.online` → `GRAS` or `Counter` |
| `wait_p95` | percentile 95 of `registration_facts.wait_min` by `sro_code` |
| `http_5xx` / `http_requests` | connector sync row counts (`http_status` starting with 5) |

`GET /api/certify/status.seed_field_hold` reports `blocked: false`, `invented: false`, `derived: true`.

SYS-02 overlays the 5xx rate **only when** `http_5xx > 0`; otherwise the certify constant **0.4** stays.
PAY-04 remains `Sum(bank_received)`.
