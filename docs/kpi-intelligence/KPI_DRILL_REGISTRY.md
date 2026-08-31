# KPI drill registry

Family drill paths. Levels are either governed dimensions or named entities (`transaction`, `case`, `network`, …).
Source: `backend/semantic/drill.py`.

## Family hierarchies

| Family | Path |
|--------|------|
| REV | state → division → district → sro → article → transaction |
| REG | state → division → district → sro → article → transaction |
| SRV | state → division → district → sro → serviceType → case |
| PEN | state → division → district → sro → ageBucket → case |
| CAP | state → division → district → sro → slot → case |
| RSK | state → division → district → sro → riskBand → case |
| CIT | state → district → journey → journeyStage → channel → session |
| SYS | state → system |
| DQA | state → district → qualityDimension |
| PAY | state → district → sro → defaceStatus |
| NW | state → district → network → entity → relationship → transaction → evidence |
| ASR | state → district → zone → micro_market → property → comparable |
| PEAK | state → district → month |
| SRO | state → division → district → sro |

## Metric overrides

| Metric | Path |
|--------|------|
| `PEN-05` | state → division → district → sro → ageBucket → case |
| `PEN-07` | state → district → sro → refundStage → case |
| `PEN-08` | state → district → sro → refundStage → case |
| `PEN-09` | state → district → sro → case |

## Named entities

| Entity | Source |
|--------|--------|
| `state` | geoLevel=state |
| `transaction` | network_transactions (NW) | executive.drill transactions_sample (REV/REG) | fraud_networks.edges fallback |
| `case` | risk_cases | refund_cases | cases |
| `relationship` | fraud_networks.edges |
| `evidence` | /api/metrics/{id}/evidence |
| `journey` | citizen_journey.funnel |
| `session` | **Analogue only** — case/session grain via `cases` (same pattern as `transaction` after FUT-TXN). Do **not** invent a `sessions` collection or session catalog IDs. |
| `micro_market` | asr_zones |
| `property` | fraud_networks property nodes / asr comparables |
| `comparable` | asr_zones.comparable_count |

## Related metric graph

Edge types: `driver_of`, `derived_from`, `correlates_with`, `parent_of`, `child_of`, `leading_indicator`, `lagging_indicator`.

| From | Relation | To |
|------|----------|----|
| `REV-01` | driver_of | `REV-05` |
| `REV-02` | driver_of | `REV-05` |
| `REV-03` | driver_of | `REV-05` |
| `REV-05` | parent_of | `REV-06` |
| `REV-04` | driver_of | `REV-06` |
| `REV-06` | derived_from | `REV-05` |
| `REV-06` | derived_from | `REV-04` |
| `REV-06` | driver_of | `REV-08` |
| `REV-09` | derived_from | `REV-06` |
| `REV-07` | driver_of | `REV-11` |
| `REV-06` | driver_of | `REV-11` |
| `REV-10` | leading_indicator | `REV-08` |
| `REV-08` | lagging_indicator | `REV-10` |
| `REG-01` | correlates_with | `REV-06` |
| `REG-02` | driver_of | `REG-03` |
| `REG-01` | driver_of | `REG-03` |
| `REG-04` | driver_of | `REG-01` |
| `REG-05` | child_of | `REG-01` |
| `REG-06` | child_of | `REG-01` |
| `REG-08` | leading_indicator | `REG-01` |
| `REG-11` | derived_from | `REG-01` |
| `REG-17` | child_of | `REG-01` |
| `REG-18` | child_of | `REG-02` |
| `REV-13` | derived_from | `REV-01` |
| `REV-12` | derived_from | `REV-06` |
| `REG-08` | parent_of | `REG-09` |
| `REG-09` | child_of | `REG-08` |
| `SRV-10` | correlates_with | `REG-08` |
| `SRV-04` | correlates_with | `SRV-05` |
| `SRV-02` | correlates_with | `SRV-09` |
| `SRV-06` | correlates_with | `SRV-07` |
| `SRV-03` | correlates_with | `PEN-10` |
| `PEN-01` | correlates_with | `SRV-03` |
| `PEN-02` | child_of | `PEN-01` |
| `PEN-03` | child_of | `PEN-01` |
| `PEN-04` | derived_from | `PEN-01` |
| `PEN-05` | leading_indicator | `PEN-10` |
| `PEN-06` | child_of | `PEN-01` |
| `PEN-10` | derived_from | `SRV-03` |
| `PEN-07` | child_of | `PEN-01` |
| `PEN-08` | child_of | `PEN-07` |
| `CAP-01` | correlates_with | `CAP-02` |
| `CAP-03` | derived_from | `CAP-02` |
| `CAP-04` | leading_indicator | `CAP-03` |
| `CAP-05` | derived_from | `PEN-01` |
| `CAP-09` | correlates_with | `CAP-01` |
| `RSK-01` | driver_of | `RSK-03` |
| `RSK-02` | driver_of | `RSK-03` |
| `RSK-04` | child_of | `RSK-01` |
| `RSK-06` | derived_from | `RSK-04` |
| `RSK-08` | correlates_with | `RSK-05` |
| `RSK-05` | derived_from | `RSK-04` |
| `RSK-07` | lagging_indicator | `RSK-06` |
| `RSK-10` | child_of | `RSK-07` |
| `RSK-11` | derived_from | `RSK-07` |
| `NW-01` | correlates_with | `RSK-04` |
| `NW-02` | child_of | `NW-01` |
| `NW-02` | correlates_with | `RSK-04` |
| `NW-07` | correlates_with | `RSK-02` |
| `NW-08` | child_of | `NW-01` |
| `NW-10` | correlates_with | `RSK-01` |
| `SRV-04` | driver_of | `CIT-06` |
| `SRV-07` | driver_of | `CIT-05` |
| `CIT-05` | correlates_with | `CIT-03` |
| `CAP-02` | correlates_with | `SRV-04` |
| `PAY-02` | child_of | `PAY-01` |
| `PAY-05` | derived_from | `PAY-04` |
| `SYS-02` | driver_of | `SYS-01` |
| `DQA-01` | driver_of | `DQA-03` |
| `ZONE-02` | correlates_with | `RSK-01` |
| `PEER-03` | driver_of | `ZONE-02` |
| `AREA-04` | parent_of | `ZONE-02` |

Query params on `/metrics/{id}`: `fy`, `geoLevel`, `geoKey`, `division`, `district`, `article`, `urbanRural`.
Command Centre still uses `/api/executive/drill/{level}/{key}` for the inspector.
