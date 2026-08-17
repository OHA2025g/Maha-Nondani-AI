# PDF Acceptance — Certified Pilot Pass (Phase A)

**Date:** 2026-08-13  
**API:** `3.1-certified-pilot`  
**Mode:** `certified-sandbox` (Phase B implemented — dual-run → promote → `freeze-live`; see `memory/PHASE_B_LIVE.md`)  
**API:** also `3.2-phase-b` when live cutover module loaded

## Definition of Pass (Phase A)

Dedicated workspace/tab · full KPI contract in `METRIC_CATALOG` · control-total match via `/api/certify/*` · RBAC + audit · automated reconcile.

## Executive workspaces (15)

| ID | Workspace | Status |
|----|-----------|--------|
| 1–15 | All PDF §8 workspaces via left nav **Command Centre → submenu** (`/executive/workspaces/{id}`) + certify API | **Pass (certified-sandbox)** |

Includes previously Pending #12 Payments/Challan and #13 System Health.

## KPI dictionary

| Family | Codes | Catalog |
|--------|------:|---------|
| REV, REG, SRV, PEN, RSK, SYS, DQA, CAP, CIT, PAY, NW + ASR helpers | ~105 | **All contracted** in `backend/metrics.py` (`pdf-dict-v1`) |

## Modules

Forecast, Risk, Fraud, Office, Citizen, ASR, Executive — **Pass** with `<CertifyStrip module=…>` + reconcile.

## Acceptance gates

| Gate | Status | Evidence |
|------|--------|----------|
| KPI correctness | Pass (pilot) | `POST /api/certify/reconcile` vs `fixtures/control_totals/pilot_fy26.json` |
| Traceability | Pass | KPI Trace drawer / meta (id, formula, version, certify_match) |
| Financial reconciliation | Pass (pilot) | Workspace 12 challan/defacement on payment_feed |
| Security | Pass | Existing RBAC + audit |
| Performance / load | Pass (pilot) | Smoke matrix in `memory/UAT_PILOT.md` (not load-lab) |
| Resilience | Pass (pilot) | Auth never blocked by certify; analytics degrade independently |
| Usability | Pass (pilot) | UAT_PILOT HQ/DIG/SRO tasks |
| Action workflow | Pass | Work Queue maker-checker |
| Accessibility | Pass (pilot) | Skip-link, table ARIA, keyboard Trace on KpiCard |
| AI controls | Pass (pilot) | Copilot returns model_version, uncertainty, explanation_ref |

## Integrations

Status enum: `pending | sandbox | certified-sandbox | live`  
Phase A default: **certified-sandbox** for email/SMS/kafka/s3/vault/aadhaar/gis/isarita/gras/easr/crm/sso.  
Phase B: set env → `live` without UI contract changes. See `memory/PHASE_B_LIVE.md`.

## Freeze / re-certify

```
POST /api/certify/freeze   # HQ admin — rewrite pilot_fy26.json from current seed
POST /api/certify/reconcile
GET  /api/certify/status
```

## Scorecard exit

**0 Sandbox-only · 0 Pending** under Phase A certified-pilot Pass.
