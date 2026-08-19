"""Governed dimensions — only those backed by project marts."""
from __future__ import annotations

# query_key is the API / URL param. field is the Mongo/fact field when different.

DIMENSIONS: dict[str, dict] = {
    "fy": {
        "id": "fy", "name": "Financial year", "query_key": "fy", "field": "fy",
        "type": "time", "grain": "year",
        "sources": ["registration_facts", "revenue_series", "drillContext"],
    },
    "year": {
        "id": "year", "name": "Calendar year", "query_key": "year", "field": "year",
        "type": "time", "sources": ["registration_facts"],
    },
    "quarter": {
        "id": "quarter", "name": "Quarter", "query_key": "quarter", "field": "quarter",
        "type": "time", "sources": ["registration_facts"],
    },
    "month": {
        "id": "month", "name": "Month", "query_key": "month", "field": "month",
        "type": "time", "sources": ["registration_facts", "revenue_series"],
    },
    "date": {
        "id": "date", "name": "Date", "query_key": "date", "field": "date",
        "type": "time", "sources": ["registration_facts", "appointment_slots"],
    },
    "geoLevel": {
        "id": "geoLevel", "name": "Geo level", "query_key": "geoLevel", "field": None,
        "type": "geo", "values": ["state", "division", "district", "sro"],
        "sources": ["drillContext", "executive.drill"],
    },
    "geoKey": {
        "id": "geoKey", "name": "Geo key", "query_key": "geoKey", "field": None,
        "type": "geo", "sources": ["drillContext"],
    },
    "division": {
        "id": "division", "name": "Division", "query_key": "division", "field": "division",
        "type": "geo", "sources": ["districts", "sros", "registration_facts"],
    },
    "district": {
        "id": "district", "name": "District", "query_key": "district", "field": "district",
        "type": "geo", "sources": ["districts", "registration_facts", "risk_cases", "refund_cases", "asr_zones"],
    },
    "sro": {
        "id": "sro", "name": "SRO / office", "query_key": "sro", "field": "sro",
        "type": "geo", "sources": ["sros", "registration_facts"],
    },
    "article": {
        "id": "article", "name": "Instrument / article", "query_key": "article", "field": "document_type",
        "type": "attribute", "sources": ["analytics.ARTICLE_SHARE", "registration_facts.document_type"],
        "note": "Overview APIs scale via ARTICLE_SHARE; MIS uses document_type.",
    },
    "propertyType": {
        "id": "propertyType", "name": "Property type", "query_key": "propertyType", "field": "property_type",
        "type": "attribute", "sources": ["registration_facts"],
    },
    "landType": {
        "id": "landType", "name": "Land / property use proxy", "query_key": "landType", "field": "land_type",
        "type": "attribute", "sources": ["registration_facts"],
        "note": "No separate property_use field in seed; land_type is the use proxy.",
    },
    "channel": {
        "id": "channel", "name": "Channel", "query_key": "channel", "field": "online",
        "type": "attribute", "values": ["Online", "Offline"],
        "sources": ["registration_facts.online"],
    },
    "urbanRural": {
        "id": "urbanRural", "name": "Urban / rural", "query_key": "urbanRural", "field": "urban_rural",
        "type": "attribute", "sources": ["districts.tier1", "registration_facts.urban_rural"],
    },
    "riskBand": {
        "id": "riskBand", "name": "Risk band", "query_key": "riskBand", "field": "risk_score",
        "type": "attribute", "derived": True,
        "sources": ["risk_cases.risk_score"],
        "note": "Bands from score: <50 Low, 50-79 Medium, >=80 High.",
    },
    "riskReason": {
        "id": "riskReason", "name": "Risk reason", "query_key": "riskReason", "field": "primary_reason",
        "type": "attribute", "sources": ["risk_cases.primary_reason"],
    },
    "reviewStatus": {
        "id": "reviewStatus", "name": "Review status", "query_key": "reviewStatus", "field": "status",
        "type": "attribute", "sources": ["risk_cases.status"],
    },
    "journeyStage": {
        "id": "journeyStage", "name": "Journey stage", "query_key": "journeyStage", "field": "stage",
        "type": "attribute", "sources": ["citizen_journey.funnel"],
    },
    "refundStage": {
        "id": "refundStage", "name": "Refund stage", "query_key": "refundStage", "field": "stage",
        "type": "attribute", "sources": ["refund_cases.stage"],
    },
    "refundReason": {
        "id": "refundReason", "name": "Refund reason", "query_key": "refundReason", "field": "type",
        "type": "attribute", "sources": ["refund_cases.type"],
    },
    "entityType": {
        "id": "entityType", "name": "Entity type", "query_key": "entityType", "field": "type",
        "type": "attribute", "values": ["party", "property", "witness"],
        "sources": ["fraud_networks.nodes"],
    },
    "investigationStatus": {
        "id": "investigationStatus", "name": "Investigation status", "query_key": "investigationStatus", "field": "status",
        "type": "attribute", "sources": ["fraud_networks.status"],
    },
    "system": {
        "id": "system", "name": "System / connector", "query_key": "system", "field": "id",
        "type": "attribute", "sources": ["connector_status"],
    },
    "qualityDimension": {
        "id": "qualityDimension", "name": "Quality dimension", "query_key": "dataField", "field": "missing_fields",
        "type": "attribute", "sources": ["registration_facts.missing_fields"],
    },
    "officer": {
        "id": "officer", "name": "Officer", "query_key": "officer", "field": "officer",
        "type": "attribute", "sources": ["registration_facts", "refund_cases"],
    },
    "slot": {
        "id": "slot", "name": "Appointment slot", "query_key": "slot", "field": "slot",
        "type": "attribute", "sources": ["appointment_slots", "registration_facts"],
    },
    "serviceType": {
        "id": "serviceType", "name": "Service / instrument type", "query_key": "serviceType", "field": "service_type",
        "type": "attribute", "values": ["Sale", "Gift", "Lease", "Mortgage", "Certified Copy"],
        "sources": ["registration_facts.service_type"],
    },
    "gender": {
        "id": "gender", "name": "Gender", "query_key": "gender", "field": "gender",
        "type": "attribute", "sources": ["registration_facts"],
    },
    "ageGroup": {
        "id": "ageGroup", "name": "Age group", "query_key": "ageGroup", "field": "age_group",
        "type": "attribute", "sources": ["registration_facts"],
    },
    "ageBucket": {
        "id": "ageBucket", "name": "Pendency age bucket", "query_key": "ageBucket", "field": "age_bucket",
        "type": "attribute", "sources": ["registration_facts"],
    },
    "defaceStatus": {
        "id": "defaceStatus", "name": "Defacement status", "query_key": "defaceStatus", "field": "deface_status",
        "type": "attribute", "sources": ["registration_facts"],
    },
    "valueRange": {
        "id": "valueRange", "name": "Consideration band", "query_key": "valueRange", "field": "value_range",
        "type": "attribute", "sources": ["registration_facts"],
    },
    "auditYear": {
        "id": "auditYear", "name": "Audit year", "query_key": "auditYear", "field": "audit_year",
        "type": "attribute", "sources": ["registration_facts"],
    },
    "inspectionTeam": {
        "id": "inspectionTeam", "name": "Inspection team", "query_key": "inspectionTeam", "field": "inspection_team",
        "type": "attribute", "sources": ["registration_facts"],
    },
    "zone": {
        "id": "zone", "name": "ASR zone", "query_key": "zone", "field": "zone_code",
        "type": "geo", "sources": ["asr_zones"],
    },
    "network": {
        "id": "network", "name": "Network", "query_key": "network", "field": "network_id",
        "type": "entity", "sources": ["fraud_networks"],
    },
    "entity": {
        "id": "entity", "name": "Entity", "query_key": "entity", "field": "id",
        "type": "entity", "sources": ["fraud_networks.nodes"],
    },
}

# Explicitly excluded: week, language, device, cohort, complaint_category,
# property_use (use landType), model_version, network_type (use entityType),
# office (alias of sro), milliseconds.

EXCLUDED = {
    "week": "No week grain in marts",
    "language": "citizen_journey.languages is statewide mix, not a filter",
    "device": "Not stored",
    "cohort": "Not stored",
    "complaint_category": "Not stored on grievances mart",
    "property_use": "Use landType",
    "model_version": "Not on risk_cases",
    "network_type": "Use entityType on network nodes",
    "office": "Same as sro",
}


def query_keys() -> set[str]:
    return {d["query_key"] for d in DIMENSIONS.values()}
