# KPI clickability audit

Scanned `67` `<KpiCard>` instances under `frontend/src/pages`.

**Clickable:** 67 · **Missing href:** 0

Governed cards must open `/metrics/:metricId` via `href={metricHref(...)}`.
Semantic-gap nearest-IDs (e.g. screened → RSK-01) remain clickable; the gap is documented in KPI_CROSSWALK.md.

## Documented non-KpiCard surfaces

| Surface | Route | Reason |
|---------|-------|--------|
| PublicPortal statewide CSAT panel | `/public` | Statewide annotation only — not linked to a catalog metric (P8 #95). |
| Run-rate strip on Executive | `/` | Derived pace/projection, not a catalog KPI card. |
| Executive workspace + MIS tiles | `/executive/workspaces/:id and /?tab=mis` | Not static KpiCard string IDs; href={metricHref(t.id)} / Open link. See WORKSPACE_TILE_AUDIT.md. Collision IDs keep catalog IDs. |

## Cards

| File | testid | Label | Metric | Clickable |
|------|--------|-------|--------|-----------|
| `frontend/src/pages/Asr.js` | as-zones | ASR Zones | AREA-04 | yes |
| `frontend/src/pages/Asr.js` | as-div | Avg Market Divergence | ZONE-02 | yes |
| `frontend/src/pages/Asr.js` | as-up | Revise Up | ZONE-02 | yes |
| `frontend/src/pages/Asr.js` | as-down | Revise Down | PEER-03 | yes |
| `frontend/src/pages/Asr.js` | as-appr | Avg Appreciation | AREA-04 | yes |
| `frontend/src/pages/Asr.js` | as-txn | Total Transactions | REG-01 | yes |
| `frontend/src/pages/Asr.js` | as-conf | Avg Confidence | PEER-03 | yes |
| `frontend/src/pages/Asr.js` | as-zonecount | Zone Register | AREA-04 | yes |
| `frontend/src/pages/Citizen.js` | cz-starts | Journey Starts | REG-08 | yes |
| `frontend/src/pages/Citizen.js` | cz-completion | Completion Rate | SRV-01 | yes |
| `frontend/src/pages/Citizen.js` | cz-abandon | Abandonment Rate | CIT-05 | yes |
| `frontend/src/pages/Citizen.js` | cz-ftr | First-Time-Right | SRV-02 | yes |
| `frontend/src/pages/Citizen.js` | cz-journey | Avg Journey Time | SRV-11 | yes |
| `frontend/src/pages/Citizen.js` | cz-digital | Digital Completion | SRV-10 | yes |
| `frontend/src/pages/Citizen.js` | cz-effort | Citizen Effort Index | CIT-06 | yes |
| `frontend/src/pages/Citizen.js` | cz-csat | CSAT | CIT-03 | yes |
| `frontend/src/pages/District 2.js` | — | — | workspace-id | yes |
| `frontend/src/pages/District.js` | — | — | workspace-id | yes |
| `frontend/src/pages/DistrictWorkspaces 2.js` | — | — | workspace-id | yes |
| `frontend/src/pages/DistrictWorkspaces.js` | — | — | workspace-id | yes |
| `frontend/src/pages/Division 2.js` | — | — | workspace-id | yes |
| `frontend/src/pages/Division.js` | — | — | workspace-id | yes |
| `frontend/src/pages/DivisionWorkspaces 2.js` | — | — | workspace-id | yes |
| `frontend/src/pages/DivisionWorkspaces.js` | — | — | workspace-id | yes |
| `frontend/src/pages/Executive.js` | — | — | workspace-id | yes |
| `frontend/src/pages/ExecutiveWorkspaces.js` | — | — | workspace-id | yes |
| `frontend/src/pages/ExecutiveWorkspaces.js` | — | — | workspace-id | yes |
| `frontend/src/pages/Forecast.js` | fc-ytd | Revenue YTD | REV-06 | yes |
| `frontend/src/pages/Forecast.js` | fc-forecast | FY Forecast | REV-10 | yes |
| `frontend/src/pages/Forecast.js` | fc-gap | Expected Gap | REV-09 | yes |
| `frontend/src/pages/Forecast.js` | fc-prob | Target Probability | REV-08 | yes |
| `frontend/src/pages/Fraud.js` | fd-leads | Active Network Leads | NW-01 | yes |
| `frontend/src/pages/Fraud.js` | fd-critical | Critical Networks | NW-02 | yes |
| `frontend/src/pages/Fraud.js` | fd-cross | Cross-District | NW-05 | yes |
| `frontend/src/pages/Fraud.js` | fd-exposure | Potential Exposure | NW-07 | yes |
| `frontend/src/pages/Fraud.js` | fd-parties | Parties Connected | NW-03 | yes |
| `frontend/src/pages/Fraud.js` | fd-props | Properties Connected | NW-03 | yes |
| `frontend/src/pages/Fraud.js` | fd-conv | Conversion Rate | NW-08 | yes |
| `frontend/src/pages/Fraud.js` | fd-fnr | False-Network Rate | NW-06 | yes |
| `frontend/src/pages/Office.js` | of-sros | Active SROs | CAP-07 | yes |
| `frontend/src/pages/Office.js` | of-wait | Avg Wait Time | SRV-04 | yes |
| `frontend/src/pages/Office.js` | of-util | Capacity Utilisation | CAP-02 | yes |
| `frontend/src/pages/Office.js` | of-ftr | First-Time-Right | SRV-02 | yes |
| `frontend/src/pages/Office.js` | of-completion | Completion Rate | SRV-01 | yes |
| `frontend/src/pages/Office.js` | of-backlog | Backlog | PEN-01 | yes |
| `frontend/src/pages/Office.js` | of-overloaded | Overloaded Offices | CAP-06 | yes |
| `frontend/src/pages/Office.js` | of-noshow | No-Show Rate | SRV-07 | yes |
| `frontend/src/pages/Refund.js` | rf-pending | Pending Cases | PEN-07 | yes |
| `frontend/src/pages/Refund.js` | rf-amount | Pending Amount | PEN-07 | yes |
| `frontend/src/pages/Refund.js` | rf-sla | SLA Compliance | SRV-03 | yes |
| `frontend/src/pages/Refund.js` | rf-90 | >90 Days | PEN-08 | yes |
| `frontend/src/pages/Refund.js` | rf-disposal | Avg Disposal | PEN-04 | yes |
| `frontend/src/pages/Refund.js` | rf-unpaid | Approved Unpaid | PEN-07 | yes |
| `frontend/src/pages/Refund.js` | rf-breach | Breach Rate | PEN-10 | yes |
| `frontend/src/pages/Refund.js` | rf-total | Case Register | PEN-07 | yes |
| `frontend/src/pages/Risk.js` | rk-screened | Cases in mart | RSK-01 | yes |
| `frontend/src/pages/Risk.js` | rk-highrisk | High-Risk Cases | RSK-04 | yes |
| `frontend/src/pages/Risk.js` | rk-exposure | Reviewable Exposure | RSK-02 | yes |
| `frontend/src/pages/Risk.js` | rk-precision | High-Risk Precision | RSK-05 | yes |
| `frontend/src/pages/Risk.js` | rk-review | Avg Review Time | RSK-09 | yes |
| `frontend/src/pages/Risk.js` | rk-fp | False-Positive Rate | RSK-08 | yes |
| `frontend/src/pages/Risk.js` | rk-confirmed | Confirmed Cases | RSK-06 | yes |
| `frontend/src/pages/Risk.js` | rk-queue | Review Queue | RSK-04 | yes |
| `frontend/src/pages/Sro 2.js` | — | — | workspace-id | yes |
| `frontend/src/pages/Sro.js` | — | — | workspace-id | yes |
| `frontend/src/pages/SroWorkspaces 2.js` | — | — | workspace-id | yes |
| `frontend/src/pages/SroWorkspaces.js` | — | — | workspace-id | yes |

All scanned KpiCards are clickable.

