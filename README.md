# MAHA-NONDANI AI

IGR Executive Command Centre — FastAPI + React + MongoDB.

## Docker (recommended)

```bash
docker compose up -d --build
```

| Service | URL |
|---------|-----|
| **App (UI)** | http://localhost:13000 |
| **API** | http://localhost:18000/api |
| **API docs** | http://localhost:18000/docs |
| Mongo (host) | `localhost:27018` |

Ports `13000` / `18000` avoid clashes with other local stacks on `3000` / `8000`.

### Demo login
- HQ: `admin@maha-nondani.gov.in` / `Admin@1221` (MFA `123456` if prompted)
- DIG: `dig@maha-nondani.gov.in` / `Dig@123`
- SRO: `sro@maha-nondani.gov.in` / `Sro@123`

```bash
docker compose logs -f backend
docker compose down
```

## KPI Intelligence

Governed metrics open from dashboard cards at `/metrics/:metricId` (one page, registry-driven). See `docs/kpi-intelligence/README.md` and `docs/kpi-intelligence/DEVELOPER_GUIDE.md`.

