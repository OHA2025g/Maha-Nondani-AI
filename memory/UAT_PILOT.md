# UAT Pilot Pack — HQ / DIG / SRO (Phase A)

Scripted decision tasks. Run against local API `:8000` + UI `:3000` after `POST /api/certify/freeze`.

## HQ (`admin@maha-nondani.gov.in`)

1. Login (MFA `123456` if enrolled).
2. Left nav → **Command Centre** submenu → **2. Revenue & Target** — confirm Certify Match badges.
3. Submenu → **12. Payments & Challan** — see payment_feed sample.
4. Submenu → **13. System Health** — see incidents.
5. Admin → Reports & Integrations — statuses `certified-sandbox` (or `live` if env set).
6. `POST /api/certify/reconcile` → `status: match`.

## DIG (`dig@maha-nondani.gov.in` / Dig@123)

1. Login; confirm scoped revenue lower than statewide.
2. Forecast page — CertifyStrip shows division scope.
3. Risk page — CertifyStrip + queue visible.
4. Work Queue — assign/transition one case.

## SRO (`sro@maha-nondani.gov.in` / Sro@123)

1. Login; district-scoped overview.
2. Office page — CertifyStrip.
3. Profile — font scale / password change available.
4. Cannot open `/admin` (redirect).

## Automated smoke

```bash
cd backend && .venv/bin/python scripts/test_certify_smoke.py
```
