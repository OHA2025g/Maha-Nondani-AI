# MAHA-NONDANI AI — Product Requirements Document

## Original Problem Statement
Based on an attached PDF, build an end-to-end application with 8 components/modules. The PDF ("MAHA_NONDANI_AI_Complete_8_Reports_Combined") is the blueprint for MAHA-NONDANI AI — a governed statewide decision-intelligence platform for the Inspector General of Registration (IGR), Government of Maharashtra.

## User Choices (confirmed)
- Data: realistic mock/seeded data in MongoDB
- Auth: JWT email/password with roles (IGR-HQ, DIG, JDR, SRO)
- Depth: all 8 modules, multi-screen deep dashboards with KPIs + charts
- AI Copilot: yes, using Mistral AI (live)
- Branding: government-style (dark command-centre, blue/gold official look)

## Architecture
- Backend: FastAPI + MongoDB (motor). Files: server.py, db.py, auth.py (Bearer JWT), seed.py (auto-seed), analytics.py (module endpoints), copilot.py (live Mistral REST).
- Frontend: React + Tailwind + recharts + custom SVG (Maharashtra map, network graph). Bearer token in localStorage. React Router protected routes, floating AI Copilot drawer.
- All routes prefixed /api. Data auto-seeds on startup (36 districts, 6 divisions, 65 SROs, risk cases, fraud networks, refunds, ASR zones, citizen journey).

## Personas
- IGR-HQ (super admin, statewide, can switch perspectives)
- DIG (division), JDR (district), SRO (office)

## Modules Implemented (2026-06)
1. Executive Command Centre — 8 KPIs, revenue-vs-target trend, division rollup, geographic map, priority actions, system health
2. Revenue Forecasting — fan chart, driver waterfall, interactive Scenario Studio (POST), accuracy metrics, early-warning alerts, district forecast
3. Undervaluation & Leakage Risk — risk heat map, score histogram, reason pareto, leakage breakdown, prioritisation funnel, officer review queue
4. Fraud & Collusion Networks — network risk map, driver composition, leads/confirmed trend, top networks, interactive SVG network explorer + node profiles
5. Office Performance & Capacity — capacity/wait map, demand & intraday queue charts, SRO scorecards, staffing optimiser (POST before/after)
6. Refund & Adjudication — pendency map, ageing, disposal trend, process funnel, SLA distribution, case register
7. Citizen Journey & Experience — journey funnel with drop-off, 5x5 friction heatmap, CSAT/effort trend, language mix, call-driver report
8. Property Market & ASR — alignment map, growth index, comparable valuation scatter, zone explorer, ASR revision simulator (POST)
Plus: Login/registration, role-based topbar, live Mistral AI Copilot (context-aware per module).

## Status
- Backend tested: 100% (25/25 pytest). Frontend E2E: all 8 modules, auth, 3 simulators, and live Copilot verified.
- Seed SRO codes deduped to be globally unique.

## Backlog / Next
- P1: Persist case-status updates (assign/track actions currently display-only)
- P1: CSV import for real IGR data
- P2: Export buttons → real CSV/PDF export
- P2: Copilot streaming responses + saved chat history UI
- P2: Deeper role scoping (SRO sees only own office data)
