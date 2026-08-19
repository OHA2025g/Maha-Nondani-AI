# KPI crosswalk

Metric version: `pdf-dict-v1`. Catalog IDs were **not renamed**.

## Canonical families

| Family | Name | Notes |
|--------|------|-------|
| REV | Revenue |  |
| REG | Registration |  |
| SRV | Service |  |
| PEN | Pendency |  |
| CAP | Capacity |  |
| RSK | Risk |  |
| PAY | Payment |  |
| CIT | Citizen |  |
| SYS | System |  |
| DQA | Data Quality |  |
| NW | Network/Fraud |  |
| ASR | ASR / Valuation | Family for ZONE/PEER/AREA; those prefixes are not renamed. |
| ZONE | ASR zone evidence | ASR |
| PEER | ASR peer coverage | ASR |
| AREA | ASR micro-markets | ASR |
| PEAK | MIS seasonal demand |  |
| SRO | MIS office ranking |  |

## Same ID, different meaning (never silently merged)

| ID | Status | Canonical decision | Migration |
|----|--------|--------------------|-----------|
| REV-07 | governed_conflict | Retain catalog Prior Year Net as REV-07. MIS series is a related view, not a second ID. | none_until_pdf-dict-v2 |
| PAY-01 | governed_conflict | Retain catalog Challans Generated (count) as PAY-01. MIS amount remains a related display (`challan_cr`) until pdf-dict-v2. | keep_id; document_unit_split; do_not_rename |
| PAY-04 | governed_conflict | Retain catalog Bank Receipts as PAY-04. Recon gap stays PAY-05. MIS title is a label error, not a new metric. | relabel_mis_title_later; keep_ids |
| RSK-01 | governed_conflict | Retain catalog count as RSK-01; value is RSK-02. | keep_ids; mis_title_is_compound_label |
| REG-17 | governed_conflict | Retain catalog count as REG-17; consideration is REG-18. | keep_ids |
| REG-05 | governed_conflict | Retain catalog Urban Share as REG-05. Rural share is REG-06. Revenue split is related, not this ID. | keep_ids |
| PEAK-01 | governed_conflict | Keep PEAK-01 as experimental MIS extension. Canonical *declared* formula is the index; MIS count is a related series until the extra catalog is versioned. | experimental; no catalog rename |
| PEN-07 | semantic_gap | PEN-07 remains refund case count. Amount cards are nearest-family aliases with semantic_gap. | dedicated amount ID only in pdf-dict-v2 |
| ZONE-02 | semantic_gap | Retain catalog ratio. Dashboard bindings are nearest-family aliases. | pdf-dict-v2 for divergence / revise-up if product requires distinct IDs |
| SRV-01 | semantic_gap | Retain catalog count. completion_rate is a nearest alias with semantic_gap. | do_not_rename SRV-01; do not treat UI % as catalog formula |
| CAP-07 | semantic_gap | Retain catalog office score. total_sros is a nearest alias with semantic_gap (not an office-count KPI in the PDF dictionary). | pdf-dict-v2 if a dedicated SRO-count ID is required |
| CIT-06 | semantic_gap | Retain catalog appointment friction %. effort_index stays a nearest-family alias with semantic_gap. | do_not_rename; pdf-dict-v2 if a dedicated effort-index ID is required |
| PEER-03 | semantic_gap | Retain catalog peer-coverage ratio. Dashboard cards stay nearest-family aliases with semantic_gap. | do_not_rename; do not invent valid_peer_groups |
| NW-03 | semantic_gap | Retain catalog watchlist count. Party/property cards stay aliases until pdf-dict-v2. | do_not_rename; split party vs property IDs only in pdf-dict-v2 |
| NW-05 | semantic_gap | Retain catalog shared-ID cluster count. cross_district stays a nearest-family alias with semantic_gap. | do_not_rename |
| NW-06 | semantic_gap | Retain catalog round-trip flag count. false_network_rate stays a nearest-family alias with semantic_gap. | do_not_rename; do not coerce % onto count |

### Collision evidence

#### REV-07

- `backend/metrics.py`: Prior Year Net (₹ Cr)
- `backend/mis.py KPI_ITEMS`: Revenue viz-a-viz years (comparison view) (₹ Cr)
- Evidence: MIS values['REV-07'] is prior-FY rupees (`_cr(fy_rev.get(prior_fy))`), matching catalog scalar. MIS title/objective describe a multi-year *view* (`revenue_by_fy`).

#### PAY-01

- `backend/metrics.py`: Challans Generated (count)
- `backend/mis.py`: Challan vs defaced (amount) (₹ Cr)
- `backend/certify.py snapshot`: 1200.0 (count-like) (count-or-unspecified)
- Evidence: Catalog unit is count; MIS computes crore; certify freeze stores 1200. Same ID, different unit.

#### PAY-04

- `backend/metrics.py`: Bank Receipts (₹ Cr)
- `backend/mis.py KPI_ITEMS`: Duty paid vs bank vs defacement (3-way recon) (₹ Cr)
- Evidence: MIS *value* for PAY-04 is bank receipts (matches catalog). MIS *title* describes 3-way recon, which catalog assigns to PAY-05.

#### RSK-01

- `backend/metrics.py`: Suspected UV Count (count)
- `backend/mis.py KPI_ITEMS`: Count and value of suspected UV (count (title claims both))
- Evidence: MIS values['RSK-01']=uv_n (count) and RSK-02=uv_exposure. Title compounds two measures.

#### REG-17

- `backend/metrics.py`: High-Value Count (count)
- `backend/mis.py KPI_ITEMS`: Count and value above threshold (count (title claims both))
- Evidence: Value already has REG-18.

#### REG-05

- `backend/metrics.py`: Urban Share of registrations (%)
- `backend/mis.py KPI_ITEMS`: Revenue and registrations (urban/rural) (%)
- Evidence: MIS values['REG-05'] is urban_regs share (matches catalog). Title mentions revenue as well; related fields hold urban/rural revenue.

#### PEAK-01

- `backend/metric_registry.py EXTRA_CATALOG`: Seasonal Peak Index (index)
- `backend/mis.py`: Peak periods (count)
- Evidence: Experimental MIS-only ID. Extra catalog describes an index; MIS computes a count.

#### PEN-07

- `backend/metrics.py`: Refund Pendency count (count)
- `frontend Refund.js`: pending_cases, pending_amount_cr, approved_unpaid_cr, register (count and ₹ Cr)
- Evidence: Four UI cards share PEN-07.

#### ZONE-02

- `backend/metrics.py`: Zones with Evidence (ratio) (n/a)
- `frontend Asr.js`: avg_divergence % and revise_up count (n/a)
- Evidence: ASR dashboard maps two different visuals onto ZONE-02.

#### SRV-01

- `backend/metrics.py`: Services Completed (count) (n/a)
- `Office.js / Citizen.js completion_rate`: Completion rate (%) (n/a)
- Evidence: None

#### CAP-07

- `backend/metrics.py`: Office Score 0-100 (n/a)
- `Office.js total_sros`: Active SRO count (n/a)
- Evidence: None

#### CIT-06

- `backend/metrics.py`: Appointment Friction (%)
- `frontend Citizen.js effort_index`: Citizen Effort Index (score 1–5)
- Evidence: Certify freeze is 14.0 (%). Dashboard effort_index is a 1–5 score. Metric overlay_from_citizen does not write CIT-06.

#### PEER-03

- `backend/metrics.py`: Peer Coverage (ratio)
- `frontend Asr.js revise_down / avg_confidence`: Revise-down count and model confidence % (n/a)
- Evidence: Certify freeze is 0.68. Seed has no valid_peer_groups field. overlay_from_zones writes ZONE-02 / AREA-04 only.

#### NW-03

- `backend/metrics.py`: Entities Watched (count)
- `frontend Fraud.js parties_connected / properties_connected`: Graph party and property node counts (n/a)
- Evidence: Two dashboard cards share NW-03. Certify freeze is 24. overlay_from_networks does not write NW-03.

#### NW-05

- `backend/metrics.py`: Shared-ID Clusters (count)
- `frontend Fraud.js cross_district`: Cross-district entity count (n/a)
- Evidence: Certify freeze is 7. Overlay does not map cross_district onto NW-05.

#### NW-06

- `backend/metrics.py`: Round-Trip Flags (count)
- `frontend Fraud.js false_network_rate`: False-network rate (%) (n/a)
- Evidence: Certify freeze is 3 (count). Dashboard is a percentage. overlay_from_networks does not write NW-06.

## Dashboard / API field aliases (legacy → canonical)

| Legacy ID | Canonical ID | Semantic gap? | Source | Notes |
|-----------|--------------|---------------|--------|-------|
| `Revenue Gap` | REV-08 | no | frontend/src/lib/drillLinks.js |  |
| `abandonment_rate` | CIT-05 | no | Citizen.js |  |
| `achievement` | REV-08 | no | analytics.KPI_CODES |  |
| `active_leads` | NW-01 | no | Fraud.js |  |
| `approved_unpaid_cr` | PEN-07 | yes | Refund.js |  |
| `availability` | SYS-01 | no | analytics.KPI_CODES |  |
| `avg_appreciation` | AREA-04 | yes | Asr.js | Appreciation % vs catalog micro-market count. |
| `avg_confidence` | PEER-03 | yes | Asr.js | Model confidence % vs catalog valid_peer_groups / properties. Overlay does not replace PEER-03. |
| `avg_disposal_days` | PEN-04 | yes | Refund.js | Refund disposal vs catalog average age of all open pendency. |
| `avg_divergence` | ZONE-02 | yes | Asr.js |  |
| `avg_journey_days` | SRV-11 | yes | Citizen.js | UI days vs catalog hours. |
| `avg_review_days` | RSK-09 | no | Risk.js |  |
| `avg_wait_min` | SRV-04 | no | Office.js |  |
| `backlog` | PEN-01 | no | Office.js |  |
| `breach_rate` | PEN-10 | no | Refund.js |  |
| `capacity_utilisation` | CAP-02 | no | Office.js |  |
| `completion_rate` | SRV-01 | yes | Office.js/Citizen.js | UI is a rate; catalog SRV-01 is completed-service count. |
| `confirmed_cases` | RSK-06 | no | Risk.js |  |
| `conversion_rate` | NW-08 | yes | Fraud.js | Lead conversion % vs catalog referrals open. |
| `critical` | NW-02 | no | Fraud.js |  |
| `cross_district` | NW-05 | yes | Fraud.js | Cross-district count vs catalog shared-ID clusters. Overlay does not replace NW-05. |
| `csat` | CIT-03 | no | Citizen.js |  |
| `digital_completion` | SRV-10 | no | Citizen.js |  |
| `effort_index` | CIT-06 | yes | Citizen.js | Effort index (1–5) vs catalog appointment friction %. Overlay does not replace CIT-06. |
| `expected_gap` | REV-09 | no | Forecast.js |  |
| `exposure_cr` | NW-07 | no | Fraud.js |  |
| `false_network_rate` | NW-06 | yes | Fraud.js | False-network % vs catalog round-trip flags. Overlay does not replace NW-06. |
| `false_positive_rate` | RSK-08 | no | Risk.js |  |
| `first_time_right` | SRV-02 | no | Office.js |  |
| `fy_forecast` | REV-10 | yes | Forecast.js | FY forecast vs catalog run-rate projection. |
| `high_risk_cases` | RSK-04 | no | Risk.js |  |
| `high_risk_precision` | RSK-05 | no | Risk.js |  |
| `journey_starts` | REG-08 | no | Citizen.js |  |
| `net_revenue_cr` | REV-06 | no | analytics.KPI_CODES |  |
| `no_show_rate` | SRV-07 | no | Office.js |  |
| `online_share` | SRV-10 | no | analytics.KPI_CODES |  |
| `over_90_days` | PEN-08 | no | Refund.js |  |
| `overloaded_offices` | CAP-06 | yes | Office.js | Office count vs catalog peak-load index. |
| `parties_connected` | NW-03 | yes | Fraud.js | Party count vs catalog Count(watchlist). Overlay does not replace NW-03. |
| `pendency` | PEN-01 | no | analytics.KPI_CODES |  |
| `pending_amount_cr` | PEN-07 | yes | Refund.js | Amount vs catalog refund case count. |
| `pending_cases` | PEN-07 | no | Refund.js |  |
| `properties_connected` | NW-03 | yes | Fraud.js | Parties and properties share NW-03 until pdf-dict-v2. Overlay does not replace NW-03. |
| `queue` | RSK-04 | yes | Risk.js | Review queue length, not score>=80 count. |
| `register` | PEN-07 | yes | Refund.js |  |
| `registrations` | REG-01 | no | analytics.KPI_CODES |  |
| `revenue_ytd` | REV-06 | no | Forecast.js |  |
| `reviewable_exposure_cr` | RSK-02 | no | Risk.js |  |
| `revise_down` | PEER-03 | yes | Asr.js | Revise-down count vs catalog peer coverage ratio. Overlay does not replace PEER-03. |
| `revise_up` | ZONE-02 | yes | Asr.js | Action count vs catalog zone-evidence ratio. |
| `risk_index` | RSK-03 | no | analytics.KPI_CODES |  |
| `screened` | RSK-01 | yes | Risk.js | UI is screened volume; catalog is UV flag count. |
| `sla_compliance` | SRV-03 | no | analytics.KPI_CODES |  |
| `statewide_csat` | CIT-03 | no | PublicPortal.js | Public panel not yet wired to /metrics. |
| `target_probability` | REV-08 | yes | Forecast.js | Probability card in achievement family; not a catalog probability KPI. |
| `total_sros` | CAP-07 | yes | Office.js | Office count vs catalog office score 0-100. |
| `total_transactions` | REG-01 | no | Asr.js |  |
| `total_zones` | AREA-04 | yes | Asr.js |  |
| `zonecount` | AREA-04 | yes | Asr.js |  |

## MIS extras (not in PDF catalog)

| ID | Name | Decision |
|----|------|----------|
| PEAK-01 | Seasonal Peak Index | Experimental extra; keep ID; unit conflict governed |
| SRO-REV | Top SRO Revenue | Experimental ranking output |
| SRO-GROWTH | Top SRO Growth | Experimental ranking output |
| SRO-LOW | Low-performing SRO Achievement | Experimental ranking output |

## Migration rule

URLs and `GET /api/metrics/{id}` resolve aliases via `resolve_metric_id`. Existing dashboard field keys on `/api/executive/overview` stay. A breaking rename requires `pdf-dict-v2` plus certify fixture freeze.
