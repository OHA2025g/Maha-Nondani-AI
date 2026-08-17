# Phase B — Live Cutover Runbook

Phase A Pass does **not** require these. UX contracts stay the same; connectors flip `certified-sandbox` → `live` after **dual-run match + promote**.

API version: `3.2-phase-b` · Module: `backend/phase_b.py`

## Flow (per connector)

```text
env URL set (or PHASE_B_SIMULATE_LIVE=1)
  → POST /api/phase-b/dual-run/{id}     # compare live extract vs fixture
  → status: live-candidate on match
  → POST /api/phase-b/promote/{id}      # only then status=live + mart sync
  → POST /api/certify/freeze-live       # write pilot_live.json (mode=live)
  → GET  /api/certify/status            # badge_ok when match + ≥1 live connector
```

Admin UI: **Reports & Integrations → Phase B — Live cutover**  
Data UI: **Admin → Data & Connectors** (Dual-run / Promote / Sync)

## Env vars

| Capability | Env vars | Effect |
|------------|----------|--------|
| i-SARITA | `ISARITA_API_URL`, `ISARITA_API_TOKEN` | Live registration_feed |
| GRAS | `GRAS_API_URL`, `GRAS_API_TOKEN` | Live payment_feed |
| e-ASR | `EASR_API_URL`, `EASR_API_TOKEN` | Live asr_feed |
| CRM | `CRM_API_URL`, `CRM_API_TOKEN` | Live crm_feed |
| GIS | `GIS_FEED_URL`, `GIS_FEED_TOKEN` | Parcel FeatureCollection swap |
| Aadhaar | `AADHAAR_API_URL`, `AADHAAR_API_TOKEN` | OTP start hits partner API |
| Kafka | `KAFKA_URL` | `POST /api/phase-b/kafka/poll` |
| Email | `RESEND_API_KEY` or `SMTP_HOST` | channels health=`live` |
| SMS | `TWILIO_ACCOUNT_SID`, … | Twilio send |
| S3 | `S3_BUCKET`, keys | evidence storage live |
| Vault | `VAULT_ADDR`, `VAULT_TOKEN` | secrets_util live |
| SSO | `SSO_CLIENT_ID`, `SSO_AUTHORIZE_URL`, `SSO_TOKEN_URL`, … | OIDC; mock remains fallback |

See `backend/.env.phase-b.example`.

## Dry-run without government credentials

```bash
# restart API with:
export PHASE_B_SIMULATE_LIVE=1
cd backend && .venv/bin/uvicorn server:app --host 0.0.0.0 --port 8000 --reload

.venv/bin/python scripts/test_phase_b_smoke.py
```

Simulate treats fixture JSON as the “live” extract so dual-run/promote/freeze-live can be exercised end-to-end.

## Dual-run checklist (ops)

1. Set connector `*_API_URL` (+ token). Restart API.
2. `GET /api/phase-b/readiness` — confirm `url_set`.
3. `POST /api/phase-b/dual-run/{id}` → `compare.status=match`.
4. `POST /api/phase-b/promote/{id}` → `status=live`.
5. Repeat for critical set (isarita, gras, easr, gis, crm).
6. `POST /api/certify/freeze-live` — baselines `pilot_live.json`.
7. Optional: `CERTIFY_MODE=live` so certify always prefers live fixture.
8. Admin integration health shows env-gated `live` for channels; connectors show `live` only after promote.

## APIs

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/phase-b/readiness` | Env + dual-run + promote matrix |
| POST | `/api/phase-b/dual-run/{id}` | Parallel compare |
| POST | `/api/phase-b/dual-run-all` | All ready connectors |
| POST | `/api/phase-b/promote/{id}` | Gate to live |
| POST | `/api/phase-b/kafka/poll` | Consume when KAFKA_URL |
| GET | `/api/phase-b/sso/authorize-url` | Live IdP URL |
| POST | `/api/certify/freeze-live` | Live control totals |

**Rule:** Sync alone never marks a connector `live`.
