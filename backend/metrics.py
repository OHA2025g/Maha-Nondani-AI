"""Governed metric contracts — full PDF primary KPI dictionary + stamping helpers."""
from __future__ import annotations

from datetime import datetime, timezone, timedelta

CERTIFIED_AS_OF = (datetime.now(timezone.utc) - timedelta(hours=6)).strftime("%Y-%m-%d")
METRIC_VERSION = "pdf-dict-v1"


def _m(id: str, label: str, formula: str, owner: str, unit: str, freshness: str = "T+1 certified", certified: bool = True) -> dict:
    return {
        "id": id, "label": label, "formula": formula, "owner": owner,
        "unit": unit, "freshness": freshness, "certified": certified, "version": METRIC_VERSION,
    }


METRIC_CATALOG: dict[str, dict] = {}

# REV-01 … REV-13
_REV = [
    ("REV-01", "Gross Stamp Duty", "Sum(stamp_duty) FY", "Finance", "₹ Cr"),
    ("REV-02", "Registration Fees", "Sum(registration_fee) FY", "Finance", "₹ Cr"),
    ("REV-03", "Other Levies", "Sum(other_levies) FY", "Finance", "₹ Cr"),
    ("REV-04", "Refunds Paid", "Sum(refunds_paid) FY", "Finance", "₹ Cr"),
    ("REV-05", "Gross Collections", "REV-01+REV-02+REV-03", "Finance", "₹ Cr"),
    ("REV-06", "Net Revenue (YTD)", "Gross - refunds_paid", "IGR-HQ / Finance", "₹ Cr"),
    ("REV-07", "Prior Year Net", "Net revenue prior FY", "Finance", "₹ Cr"),
    ("REV-08", "Target Achievement", "net_revenue / annual_target * 100", "IGR-HQ", "%"),
    ("REV-09", "Target Gap", "annual_target - net_revenue", "Finance", "₹ Cr"),
    ("REV-10", "Run-Rate Projection", "monthly_pace * 12", "Finance", "₹ Cr"),
    ("REV-11", "YoY Growth", "(net - prior_net) / prior_net * 100", "Finance", "%"),
    ("REV-12", "Working-Day Pace", "net / working_days_elapsed", "Finance", "₹ Cr/day"),
    ("REV-13", "Component Mix Share", "stamp_duty / gross * 100", "Finance", "%"),
]
for i, lab, form, own, unit in _REV:
    METRIC_CATALOG[i] = _m(i, lab, form, own, unit)

_REG = [
    ("REG-01", "Registrations", "Count(completed registrations)", "Operations", "count", "Near real-time"),
    ("REG-02", "Registration Value", "Sum(consideration)", "Operations", "₹ Cr", "Daily"),
    ("REG-03", "Avg Consideration", "REG-02/REG-01", "Operations", "₹ L", "Daily"),
    ("REG-04", "Instrument Mix Top", "Share of top instrument family", "Operations", "%", "Daily"),
    ("REG-05", "Urban Share", "urban_regs / total * 100", "Operations", "%", "Daily"),
    ("REG-06", "Rural Share", "rural_regs / total * 100", "Operations", "%", "Daily"),
    ("REG-07", "Property-Use Diversity", "Entropy of property_use classes", "Valuation", "index", "Weekly"),
    ("REG-08", "Online Starts", "Count(online journey starts)", "Citizen Service", "count", "Daily"),
    ("REG-09", "Online Completions", "Count(online completions)", "Citizen Service", "count", "Daily"),
    ("REG-10", "Market Density Index", "regs per 1000 population (proxy)", "Planning", "index", "Monthly"),
    ("REG-11", "Registrations Over Time", "Count(completed) by month", "Operations", "count", "Daily"),
    ("REG-12", "Joint Ownership Share", "joint / completed * 100", "Operations", "%", "Daily"),
    ("REG-13", "Women's Name Share", "woman_owner / completed * 100", "Operations", "%", "Daily"),
    ("REG-14", "Mutation Completion", "mutated / completed * 100", "Operations", "%", "Daily"),
    ("REG-15", "Rejection Rate", "rejected / (completed+rejected) * 100", "Operations", "%", "Daily"),
    ("REG-16", "Registration Density", "regs / population_proxy * 1000", "Planning", "per 1k", "Monthly"),
    ("REG-17", "High-Value Count", "Count(consideration >= 1 Cr)", "Operations", "count", "Daily"),
    ("REG-18", "High-Value Consideration", "Sum(consideration) high-value", "Operations", "₹ Cr", "Daily"),
]
for row in _REG:
    METRIC_CATALOG[row[0]] = _m(row[0], row[1], row[2], row[3], row[4], row[5], certified=False if row[0] >= "REG-11" else True)

_SRV = [
    ("SRV-01", "Services Completed", "Count(completed services)", "SRO", "count"),
    ("SRV-02", "First-Time-Right", "FTR completions / total * 100", "SRO", "%"),
    ("SRV-03", "SLA Compliance", "within_sla / total * 100", "SRO / DIG", "%"),
    ("SRV-04", "Median Wait (min)", "Median(queue_wait_minutes)", "Office Ops", "min"),
    ("SRV-05", "P90 Wait (min)", "P90(queue_wait_minutes)", "Office Ops", "min"),
    ("SRV-06", "Appointment Utilisation", "used_slots / offered_slots * 100", "Office Ops", "%"),
    ("SRV-07", "No-Show Rate", "no_shows / booked * 100", "Office Ops", "%"),
    ("SRV-08", "Digital Channel Share", "digital_services / total * 100", "IT", "%"),
    ("SRV-09", "Rework Rate", "rework / completions * 100", "SRO", "%"),
    ("SRV-10", "Online Share", "online_registrations / total * 100", "Citizen Service / IT", "%"),
    ("SRV-11", "Avg Completion Time", "Avg(completion_hours) completed", "SRO", "hours"),
]
for i, lab, form, own, unit in _SRV:
    METRIC_CATALOG[i] = _m(i, lab, form, own, unit, "Daily", certified=(i != "SRV-11"))

_PEN = [
    ("PEN-01", "Pendency", "Count(open pendency items)", "Operations", "count"),
    ("PEN-02", "Pendency >7d", "Count(open and age>7)", "Operations", "count"),
    ("PEN-03", "Pendency >30d", "Count(open and age>30)", "Operations", "count"),
    ("PEN-04", "Avg Age (days)", "Avg(age_days) open items", "Operations", "days"),
    ("PEN-05", "Breach Forecast", "Count(forecast to breach SLA)", "Operations", "count"),
    ("PEN-06", "Escalations Open", "Count(escalated open)", "DIG", "count"),
    ("PEN-07", "Refund Pendency", "Count(open refund cases)", "Refund Authority", "count"),
    ("PEN-08", "Refund Ageing 90+", "Count(refund age>=90)", "Refund Authority", "count"),
    ("PEN-09", "Adjudication Queue", "Count(open adjudication)", "Adjudication", "count"),
    ("PEN-10", "SLA Breach Rate", "breached / due * 100", "Operations", "%"),
]
for i, lab, form, own, unit in _PEN:
    METRIC_CATALOG[i] = _m(i, lab, form, own, unit, "Daily")

_RSK = [
    ("RSK-01", "Suspected UV Count", "Count(UV flags)", "Revenue Assurance", "count", False),
    ("RSK-02", "Suspected UV Exposure", "Sum(indicative_exposure)", "Revenue Assurance", "₹ Cr", False),
    ("RSK-03", "Risk Index", "Weighted composite risk", "Revenue Assurance", "index", False),
    ("RSK-04", "High-Risk Cases", "Count(score>=80)", "Revenue Assurance", "count", False),
    ("RSK-05", "Precision (High-Risk)", "confirmed / reviewed high-risk", "Revenue Assurance", "%", False),
    ("RSK-06", "Confirmed Leakage", "Count(confirmed)", "Revenue Assurance", "count", True),
    ("RSK-07", "Recovery Raised", "Sum(demand_raised)", "Recovery", "₹ Cr", True),
    ("RSK-08", "False-Positive Rate", "cleared / reviewed", "Revenue Assurance", "%", False),
    ("RSK-09", "Avg Review Days", "Avg(review_cycle_days)", "Revenue Assurance", "days", True),
    ("RSK-10", "Recovery Collected", "Sum(collected)", "Recovery", "₹ Cr", True),
    ("RSK-11", "Outstanding Recovery", "raised - collected - held", "Recovery", "₹ Cr", True),
    ("RSK-12", "Audit Objections Outstanding", "Count(audit_open)", "Audit", "count", False),
    ("RSK-13", "Duty Deficiency Cases", "Count(deficiency)", "Revenue Assurance", "count", False),
    ("RSK-14", "Litigation / Encumbrance", "Count(litigation)", "Legal", "count", False),
    ("RSK-15", "Inspection Extra Revenue", "Sum(inspection_extra_cr)", "Inspection", "₹ Cr", False),
]
for i, lab, form, own, unit, cert in _RSK:
    METRIC_CATALOG[i] = _m(i, lab, form, own, unit, "Daily", certified=cert)

_SYS = [
    ("SYS-01", "System Availability", "Uptime core services", "IT", "%", "Live"),
    ("SYS-02", "API Error Rate", "5xx / requests * 100", "IT", "%", "Live"),
    ("SYS-03", "MTTD (min)", "Mean time to detect", "IT", "min", "Weekly"),
    ("SYS-04", "MTTR (min)", "Mean time to restore", "IT", "min", "Weekly"),
    ("SYS-05", "Incidents Open", "Count(open incidents)", "IT", "count", "Live"),
    ("SYS-06", "Dep Health Score", "Avg(dependency health)", "IT", "%", "Live"),
]
for i, lab, form, own, unit, fr in _SYS:
    METRIC_CATALOG[i] = _m(i, lab, form, own, unit, fr)

_DQA = [
    ("DQA-01", "Completeness", "mandatory fields present %", "Data Office", "%"),
    ("DQA-02", "Timeliness", "records within freshness SLA %", "Data Office", "%"),
    ("DQA-03", "Certification Rate", "certified aggregates / published %", "Data Office", "%"),
    ("DQA-04", "Duplicate Rate", "duplicate groups / records %", "Data Office", "%"),
    ("DQA-05", "Schema Validity", "schema-valid records %", "Data Office", "%"),
    ("DQA-06", "Lineage Coverage", "entities with lineage %", "Data Office", "%"),
    ("DQA-07", "Missing / Incorrect %", "records with missing fields / total * 100", "Data Office", "%"),
]
for i, lab, form, own, unit in _DQA:
    METRIC_CATALOG[i] = _m(i, lab, form, own, unit, "Daily", certified=(i != "DQA-07"))

_CAP = [
    ("CAP-01", "Counter Throughput", "completions / counter-hour", "Office Ops", "per hr"),
    ("CAP-02", "Utilisation", "busy_time / available * 100", "Office Ops", "%"),
    ("CAP-03", "Staffing Gap", "required - available FTEs", "Office Ops", "FTE"),
    ("CAP-04", "Demand Forecast", "predicted arrivals next day", "Office Ops", "count"),
    ("CAP-05", "Backlog Burn-down", "projected days to clear", "Office Ops", "days"),
    ("CAP-06", "Peak Load Index", "peak_hour / avg_hour", "Office Ops", "index"),
    ("CAP-07", "Office Score", "composite scorecard 0-100", "DIG", "score"),
    ("CAP-08", "Cost to Serve", "cost / registration", "Finance", "₹"),
    ("CAP-09", "Registrations per Officer", "completed / distinct officer", "Office Ops", "count"),
]
for i, lab, form, own, unit in _CAP:
    METRIC_CATALOG[i] = _m(i, lab, form, own, unit, "Daily", certified=(i != "CAP-09"))

_CIT = [
    ("CIT-01", "Grievances Open", "Count(open grievances)", "Citizen Service", "count"),
    ("CIT-02", "Grievance SLA", "within_sla / total * 100", "Citizen Service", "%"),
    ("CIT-03", "CSAT", "Avg(csat_score)", "Citizen Service", "score"),
    ("CIT-04", "NPS", "promoters - detractors", "Citizen Service", "score"),
    ("CIT-05", "Abandonment Rate", "abandons / starts * 100", "Citizen Service", "%"),
    ("CIT-06", "Appointment Friction", "reschedule+fail / booked * 100", "Citizen Service", "%"),
    ("CIT-07", "Payment Failure Rate", "pay_fail / pay_attempts * 100", "IT", "%"),
    ("CIT-08", "First Contact Resolution", "FCR / contacts * 100", "Citizen Service", "%"),
]
for i, lab, form, own, unit in _CIT:
    METRIC_CATALOG[i] = _m(i, lab, form, own, unit, "Daily")

_PAY = [
    ("PAY-01", "Challans Generated", "Count(challans)", "Treasury", "count"),
    ("PAY-02", "Defacement Match Rate", "matched / challans * 100", "Treasury", "%"),
    ("PAY-03", "Unreconciled Amount", "Sum(unmatched)", "Treasury", "₹ Cr"),
    ("PAY-04", "Bank Receipts", "Sum(bank_received)", "Treasury", "₹ Cr"),
    ("PAY-05", "3-Way Recon Gap", "challan - bank - unmatched deface", "Treasury", "₹ Cr"),
]
for i, lab, form, own, unit in _PAY:
    METRIC_CATALOG[i] = _m(i, lab, form, own, unit, "Daily", certified=i not in ("PAY-04", "PAY-05"))

_NW = [
    ("NW-01", "Active Networks", "Count(open networks)", "Vigilance", "count", False),
    ("NW-02", "High-Risk Networks", "Count(risk>=high)", "Vigilance", "count", False),
    ("NW-03", "Entities Watched", "Count(watchlist)", "Vigilance", "count", False),
    ("NW-04", "New Edges (7d)", "Count(new edges 7d)", "Vigilance", "count", False),
    ("NW-05", "Shared-ID Clusters", "Count(shared id clusters)", "Vigilance", "count", False),
    ("NW-06", "Round-Trip Flags", "Count(cyclical patterns)", "Vigilance", "count", False),
    ("NW-07", "Value at Risk", "Sum(network VaR)", "Vigilance", "₹ Cr", False),
    ("NW-08", "Referrals Open", "Count(open referrals)", "Vigilance", "count", False),
    ("NW-09", "Prosecution Active", "Count(prosecution)", "Vigilance", "count", True),
    ("NW-10", "UV-Linked Networks", "Count(networks with UV)", "Vigilance", "count", False),
]
for i, lab, form, own, unit, cert in _NW:
    METRIC_CATALOG[i] = _m(i, lab, form, own, unit, "Daily", certified=cert)

# ASR helpers
for i, lab, form in [
    ("ZONE-02", "Zones with Evidence", "zones_with_comps / zones"),
    ("PEER-03", "Peer Coverage", "valid_peer_groups / properties"),
    ("AREA-04", "Micro-markets Active", "Count(active micro-markets)"),
]:
    METRIC_CATALOG[i] = _m(i, lab, form, "Valuation", "ratio", "Weekly", certified=False)


def metric_meta(metric_id: str) -> dict:
    base = METRIC_CATALOG.get(metric_id, {
        "id": metric_id, "label": metric_id, "formula": "See KPI dictionary",
        "owner": "IGR", "unit": "", "freshness": "Unknown", "certified": False,
        "version": METRIC_VERSION,
    })
    return {**base, "as_of": CERTIFIED_AS_OF}


def stamp_kpis(kpis: dict, mapping: dict[str, str]) -> dict:
    out = dict(kpis)
    out["_meta"] = {key: metric_meta(mid) for key, mid in mapping.items()}
    out["_as_of"] = CERTIFIED_AS_OF
    out["_scope_note"] = "Governed decision-support figures; thresholds are departmental policy."
    out["_metric_version"] = METRIC_VERSION
    return out
