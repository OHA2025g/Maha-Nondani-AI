# Filter / dimension registry

Governed dimensions only. A dimension is listed if a project mart, API query param, or seed field supports it.
Source of truth: `backend/semantic/dimensions.py` + `backend/semantic/filters.py`.

## Included dimensions

| id | Name | Query key | Field | Type | Sources |
|----|------|-----------|-------|------|---------|
| `fy` | Financial year | `fy` | `fy` | time | registration_facts, revenue_series, drillContext |
| `year` | Calendar year | `year` | `year` | time | registration_facts |
| `quarter` | Quarter | `quarter` | `quarter` | time | registration_facts |
| `month` | Month | `month` | `month` | time | registration_facts, revenue_series |
| `date` | Date | `date` | `date` | time | registration_facts, appointment_slots |
| `geoLevel` | Geo level | `geoLevel` | `None` | geo | drillContext, executive.drill |
| `geoKey` | Geo key | `geoKey` | `None` | geo | drillContext |
| `division` | Division | `division` | `division` | geo | districts, sros, registration_facts |
| `district` | District | `district` | `district` | geo | districts, registration_facts, risk_cases, refund_cases, asr_zones |
| `sro` | SRO / office | `sro` | `sro` | geo | sros, registration_facts |
| `article` | Instrument / article | `article` | `document_type` | attribute | analytics.ARTICLE_SHARE, registration_facts.document_type |
| `propertyType` | Property type | `propertyType` | `property_type` | attribute | registration_facts |
| `landType` | Land / property use proxy | `landType` | `land_type` | attribute | registration_facts |
| `channel` | Channel | `channel` | `online` | attribute | registration_facts.online |
| `urbanRural` | Urban / rural | `urbanRural` | `urban_rural` | attribute | districts.tier1, registration_facts.urban_rural |
| `riskBand` | Risk band | `riskBand` | `risk_score` | attribute | risk_cases.risk_score |
| `riskReason` | Risk reason | `riskReason` | `primary_reason` | attribute | risk_cases.primary_reason |
| `reviewStatus` | Review status | `reviewStatus` | `status` | attribute | risk_cases.status |
| `journeyStage` | Journey stage | `journeyStage` | `stage` | attribute | citizen_journey.funnel |
| `refundStage` | Refund stage | `refundStage` | `stage` | attribute | refund_cases.stage |
| `refundReason` | Refund reason | `refundReason` | `type` | attribute | refund_cases.type |
| `entityType` | Entity type | `entityType` | `type` | attribute | fraud_networks.nodes |
| `investigationStatus` | Investigation status | `investigationStatus` | `status` | attribute | fraud_networks.status |
| `system` | System / connector | `system` | `id` | attribute | connector_status |
| `qualityDimension` | Quality dimension | `dataField` | `missing_fields` | attribute | registration_facts.missing_fields |
| `officer` | Officer | `officer` | `officer` | attribute | registration_facts, refund_cases |
| `slot` | Appointment slot | `slot` | `slot` | attribute | appointment_slots, registration_facts |
| `serviceType` | Service / instrument type | `serviceType` | `service_type` | attribute | registration_facts.service_type |
| `gender` | Gender | `gender` | `gender` | attribute | registration_facts |
| `ageGroup` | Age group | `ageGroup` | `age_group` | attribute | registration_facts |
| `ageBucket` | Pendency age bucket | `ageBucket` | `age_bucket` | attribute | registration_facts |
| `defaceStatus` | Defacement status | `defaceStatus` | `deface_status` | attribute | registration_facts |
| `valueRange` | Consideration band | `valueRange` | `value_range` | attribute | registration_facts |
| `auditYear` | Audit year | `auditYear` | `audit_year` | attribute | registration_facts |
| `inspectionTeam` | Inspection team | `inspectionTeam` | `inspection_team` | attribute | registration_facts |
| `zone` | ASR zone | `zone` | `zone_code` | geo | asr_zones |
| `network` | Network | `network` | `network_id` | entity | fraud_networks |
| `entity` | Entity | `entity` | `id` | entity | fraud_networks.nodes |

## Explicitly excluded (no project data)

| Candidate | Reason |
|-----------|--------|
| week | No week grain in marts |
| language | citizen_journey.languages is statewide mix, not a filter |
| device | Not stored |
| cohort | Not stored |
| complaint_category | Not stored on grievances mart |
| property_use | Use landType |
| model_version | Not on risk_cases |
| network_type | Use entityType on network nodes |
| office | Same as sro |

## Family default filter packs

Every metric declares **supported**, **default**, **required**, **hidden**, and **scope_restrictions**.

| Family | Supported | Default | Required | Hidden | Scope |
|--------|-----------|---------|----------|--------|-------|
| REV | fy, year, quarter, month, division, district, sro, article, urbanRural, channel, propertyType | fy, district | fy | geoLevel, geoKey | rbac_jurisdiction |
| REG | fy, month, division, district, sro, article, urbanRural, propertyType, landType, channel, gender, ageGroup | fy, district | fy | geoLevel, geoKey | rbac_jurisdiction |
| SRV | fy, division, district, sro, slot, channel, officer, serviceType | fy, district | fy | geoLevel, geoKey | rbac_jurisdiction |
| PEN | fy, division, district, sro, ageBucket, officer | fy, district | fy | geoLevel, geoKey | rbac_jurisdiction |
| CAP | fy, division, district, sro, slot, officer | fy, district | fy | geoLevel, geoKey | rbac_jurisdiction |
| RSK | fy, division, district, sro, riskBand, riskReason, reviewStatus, article, propertyType | fy, district | fy | geoLevel, geoKey | rbac_jurisdiction |
| PAY | fy, district, sro, defaceStatus, valueRange | fy, district | fy | geoLevel, geoKey | rbac_jurisdiction |
| CIT | fy, district, urbanRural, channel, journeyStage | fy, district | fy | geoLevel, geoKey | rbac_jurisdiction |
| SYS | fy, system | fy | fy | geoLevel, geoKey, division, district, sro | hq_or_it |
| DQA | fy, district, qualityDimension | fy | fy | geoLevel, geoKey | rbac_jurisdiction |
| NW | fy, division, district, sro, network, entity, entityType, investigationStatus | fy, district | fy | geoLevel, geoKey | rbac_jurisdiction |
| ASR | fy, district, zone, urbanRural | fy, district | fy | geoLevel, geoKey | rbac_jurisdiction |
| PEAK | fy, month, quarter, year, district | fy | fy | geoLevel, geoKey | rbac_jurisdiction |
| SRO | fy, division, district, sro | fy, district | fy | geoLevel, geoKey | rbac_jurisdiction |

## Metric overrides

| Metric | Supported filters |
|--------|-------------------|
| `REV-06` | fy, month, division, district, sro, article, landType, channel |
| `RSK-01` | fy, division, district, sro, riskBand, riskReason, article, propertyType |
| `PEN-07` | fy, division, district, sro, refundStage, refundReason, officer |
| `PEN-08` | fy, division, district, sro, refundStage, ageBucket |
| `CIT-03` | fy, district, urbanRural, journeyStage |
| `PAY-01` | fy, district, sro, defaceStatus, valueRange |
| `DQA-07` | fy, district, sro, qualityDimension |

Machine-readable pack: `backend/config/kpi_semantic.json`.
Runtime: `get_governed_metric(id).filters`.
