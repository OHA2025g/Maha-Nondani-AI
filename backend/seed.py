import random
import math
import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from db import db
from risk_net import project_network_transactions

R = random.Random(42)

DIVISIONS = {
    "Konkan": ["Mumbai City", "Mumbai Suburban", "Thane", "Palghar", "Raigad", "Ratnagiri", "Sindhudurg"],
    "Pune": ["Pune", "Satara", "Sangli", "Solapur", "Kolhapur"],
    "Nashik": ["Nashik", "Dhule", "Nandurbar", "Jalgaon", "Ahmednagar"],
    "Ch. Sambhajinagar": ["Ch. Sambhajinagar", "Jalna", "Beed", "Latur", "Dharashiv", "Nanded", "Parbhani", "Hingoli"],
    "Amravati": ["Amravati", "Akola", "Yavatmal", "Buldhana", "Washim"],
    "Nagpur": ["Nagpur", "Wardha", "Bhandara", "Gondia", "Chandrapur", "Gadchiroli"],
}

# approx lat/lng for map placement
COORDS = {
    "Mumbai City": (18.96, 72.82), "Mumbai Suburban": (19.11, 72.86), "Thane": (19.30, 72.97),
    "Palghar": (19.69, 72.76), "Raigad": (18.51, 73.18), "Ratnagiri": (16.99, 73.30),
    "Sindhudurg": (16.13, 73.68), "Pune": (18.52, 73.86), "Satara": (17.69, 74.00),
    "Sangli": (16.85, 74.58), "Solapur": (17.66, 75.90), "Kolhapur": (16.70, 74.24),
    "Nashik": (19.99, 73.79), "Dhule": (20.90, 74.77), "Nandurbar": (21.37, 74.24),
    "Jalgaon": (21.01, 75.56), "Ahmednagar": (19.09, 74.74), "Ch. Sambhajinagar": (19.88, 75.34),
    "Jalna": (19.84, 75.88), "Beed": (18.99, 75.76), "Latur": (18.40, 76.58),
    "Dharashiv": (18.19, 76.04), "Nanded": (19.15, 77.32), "Parbhani": (19.27, 76.77),
    "Hingoli": (19.72, 77.15), "Amravati": (20.93, 77.75), "Akola": (20.70, 77.00),
    "Yavatmal": (20.39, 78.13), "Buldhana": (20.53, 76.18), "Washim": (20.11, 77.13),
    "Nagpur": (21.15, 79.09), "Wardha": (20.75, 78.60), "Bhandara": (21.17, 79.65),
    "Gondia": (21.46, 80.19), "Chandrapur": (19.95, 79.30), "Gadchiroli": (20.18, 80.00),
}

TIER1 = {"Mumbai City", "Mumbai Suburban", "Thane", "Pune", "Nagpur", "Nashik"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _rc(a, b):
    return round(R.uniform(a, b), 2)


async def already_seeded():
    """True only when MAHA-NONDANI district schema is present (not leftover foreign data)."""
    sample = await db.districts.find_one({}, {"revenue_cr": 1, "name": 1})
    return bool(sample and "revenue_cr" in sample)


async def seed_all(force=False):
    sample = await db.districts.find_one({})
    stale = bool(sample and "revenue_cr" not in sample)
    if force or stale:
        for c in ["districts", "sros", "revenue_series", "risk_cases", "fraud_networks",
                  "network_transactions",
                  "refund_cases", "asr_zones", "citizen_journey",
                  "cj_journeys", "cj_journey_events",
                  "registration_facts", "appointment_slots"]:
            await db[c].delete_many({})
    elif await already_seeded():
        await ensure_mis_facts()
        await ensure_network_transactions()
        await ensure_metric_indexes()
        from cj_journey_mart import ensure_cj_journey_mart
        await ensure_cj_journey_mart()
        return

    districts = []
    for division, dnames in DIVISIONS.items():
        for name in dnames:
            tier1 = name in TIER1
            base = R.uniform(1800, 5200) if tier1 else R.uniform(120, 1400)
            target = base * R.uniform(1.02, 1.18)
            lat, lng = COORDS[name]
            districts.append({
                "id": str(uuid.uuid4()),
                "name": name,
                "division": division,
                "lat": lat, "lng": lng,
                "tier1": tier1,
                "revenue_cr": round(base, 1),
                "target_cr": round(target, 1),
                "registrations": int(base * R.uniform(180, 320)),
                "online_share": round(R.uniform(38, 82), 1),
                "pendency": int(R.uniform(20, 900) * (2 if tier1 else 1)),
                "sla_compliance": round(R.uniform(72, 98), 1),
                "risk_index": round(R.uniform(8, 78), 1),
                "growth_yoy": round(R.uniform(-6, 22), 1),
                "avg_wait_min": round(R.uniform(12, 95), 0),
                "csat": round(R.uniform(3.1, 4.7), 2),
            })
    await db.districts.insert_many([dict(d) for d in districts])

    # SROs
    sros = []
    gidx = 0
    for d in districts:
        n = 4 if d["tier1"] else R.randint(1, 2)
        for i in range(1, n + 1):
            gidx += 1
            cap = R.randint(60, 220)
            demand = int(cap * R.uniform(0.6, 1.4))
            staff = R.randint(4, 22)
            p50 = R.uniform(8, 45)
            sros.append({
                "id": str(uuid.uuid4()),
                "code": f"{d['name'][:3].upper()}-{gidx:03d}",
                "name": f"{d['name']} SRO {i}",
                "district": d["name"],
                "division": d["division"],
                "capacity": cap,
                "demand": demand,
                "staff": staff,
                "utilisation": round(min(demand / cap * 100, 140), 1),
                "wait_p50": round(p50, 0),
                "wait_p90": round(p50 * R.uniform(1.8, 3.2), 0),
                "completion_rate": round(R.uniform(78, 99), 1),
                "first_time_right": round(R.uniform(70, 97), 1),
                "grievances": R.randint(0, 40),
                "backlog": R.randint(0, 350),
                "no_show_rate": round(R.uniform(4, 22), 1),
                "score": round(R.uniform(48, 96), 1),
            })
    await db.sros.insert_many([dict(s) for s in sros])

    # Revenue series (48 months) + 12 month forecast
    series = []
    start = datetime(2022, 1, 1)
    total_now = sum(d["revenue_cr"] for d in districts) / 12
    val = total_now * 0.72
    for i in range(48):
        dt = start + timedelta(days=30 * i)
        season = 1 + 0.18 * math.sin((dt.month / 12) * 2 * math.pi + 1)
        val = val * (1 + R.uniform(0.002, 0.02)) * season / (1 + 0.05 * math.sin(i))
        actual = round(val * R.uniform(0.95, 1.05), 1)
        target = round(val * R.uniform(0.98, 1.08), 1)
        series.append({"period": dt.strftime("%b %y"), "type": "actual",
                       "actual": actual, "target": target, "idx": i})
    last = series[-1]["actual"]
    for j in range(1, 13):
        dt = start + timedelta(days=30 * (48 + j))
        f = last * (1 + 0.01 * j) * (1 + R.uniform(-0.01, 0.01))
        band = f * (0.03 + 0.006 * j)
        series.append({"period": dt.strftime("%b %y"), "type": "forecast",
                       "forecast": round(f, 1), "lower": round(f - band, 1),
                       "upper": round(f + band, 1),
                       "target": round(f * R.uniform(0.98, 1.05), 1), "idx": 48 + j})
    await db.revenue_series.insert_one({"id": "statewide", "series": series})

    # Undervaluation risk cases
    reasons = ["ASR-Market Divergence", "Below Peer P5", "Area Inconsistency",
               "Article Misclassification", "Excess Concession", "Post-Reg Correction",
               "Structured Split", "Related-Party Transfer"]
    risk_cases = []
    for i in range(180):
        d = R.choice(districts)
        s = R.choice([x for x in sros if x["district"] == d["name"]] or sros)
        risk = round(R.uniform(35, 99), 1)
        declared = R.uniform(20, 900)
        asr = declared * R.uniform(1.05, 1.9)
        exposure = round((asr - declared) * R.uniform(0.05, 0.07), 2)
        risk_cases.append({
            "id": str(uuid.uuid4()),
            "case_no": f"UVR-{2025}{i:04d}",
            "district": d["name"], "division": d["division"], "sro": s["code"],
            "risk_score": risk,
            "confidence": round(R.uniform(55, 98), 1),
            "exposure_lakh": exposure,
            "declared_lakh": round(declared, 1),
            "asr_lakh": round(asr, 1),
            "peer_gap_pct": round(R.uniform(5, 55), 1),
            "primary_reason": R.choice(reasons),
            "reasons": R.sample(reasons, R.randint(1, 3)),
            "status": R.choice(["Open", "Open", "Under Review", "Confirmed", "Cleared"]),
            "assignee": s["code"],
            "sla_days_left": R.randint(-4, 20),
            "created": (datetime(2025, 1, 1) + timedelta(days=R.randint(0, 300))).strftime("%Y-%m-%d"),
        })
    await db.risk_cases.insert_many([dict(x) for x in risk_cases])

    # Fraud networks
    first = ["Ramesh", "Suresh", "Anil", "Vijay", "Prakash", "Deepak", "Sanjay", "Nitin", "Amit", "Rahul", "Sunil", "Manoj"]
    lastn = ["Sharma", "Patil", "Deshmukh", "Kulkarni", "Jadhav", "Shinde", "Pawar", "Gupta", "Joshi", "Naik"]
    networks = []
    for i in range(12):
        d = R.choice(districts)
        n_parties = R.randint(5, 12)
        n_props = R.randint(4, 10)
        nodes, edges = [], []
        party_ids = []
        for p in range(n_parties):
            pid = f"P{i}_{p}"
            party_ids.append(pid)
            nodes.append({"id": pid, "label": f"{R.choice(first)} {R.choice(lastn)}",
                          "type": "party", "risk": round(R.uniform(30, 95), 0)})
        prop_ids = []
        for p in range(n_props):
            pid = f"PR{i}_{p}"
            prop_ids.append(pid)
            nodes.append({"id": pid, "label": f"Prop {d['name'][:3].upper()}-{R.randint(100,999)}",
                          "type": "property", "risk": round(R.uniform(20, 80), 0)})
        # witness/intermediary
        for p in range(R.randint(1, 3)):
            wid = f"W{i}_{p}"
            nodes.append({"id": wid, "label": f"{R.choice(first)} {R.choice(lastn)} (Witness)",
                          "type": "witness", "risk": round(R.uniform(40, 90), 0)})
            for _ in range(R.randint(2, 4)):
                edges.append({"source": wid, "target": R.choice(prop_ids), "type": "witnessed"})
        for _ in range(R.randint(n_parties, n_parties * 2)):
            edges.append({"source": R.choice(party_ids), "target": R.choice(prop_ids), "type": "transacted"})
        for _ in range(R.randint(2, 5)):
            a, b = R.sample(party_ids, 2)
            edges.append({"source": a, "target": b, "type": "shared-identifier"})
        exposure = round(R.uniform(50, 900), 1)
        networks.append({
            "id": str(uuid.uuid4()),
            "network_id": f"NET-{2025}{i:03d}",
            "name": f"{d['name']} Cluster {i+1}",
            "district": d["name"], "division": d["division"],
            "risk_score": round(R.uniform(55, 98), 1),
            "severity": R.choice(["Critical", "Critical", "High", "High", "Medium"]),
            "parties": n_parties, "properties": n_props,
            "exposure_lakh": exposure,
            "evidence_strength": round(R.uniform(40, 95), 0),
            "cross_district": R.random() < 0.4,
            "cycle_count": R.randint(0, 4),
            "status": R.choice(["Lead", "Lead", "Investigating", "Referred"]),
            "nodes": nodes, "edges": edges,
        })
    await db.fraud_networks.insert_many([dict(x) for x in networks])
    txns = project_network_transactions(networks)
    if txns:
        await db.network_transactions.insert_many(txns)

    # Refund & adjudication cases
    stages = ["Intake", "Scrutiny", "Clarification", "Approval", "Payment"]
    rtypes = ["Excess Stamp Duty", "Cancelled Deed", "Duplicate Payment", "Adjudication Refund", "Court Order"]
    refunds = []
    for i in range(220):
        d = R.choice(districts)
        age = R.randint(1, 180)
        amt = round(R.uniform(0.2, 25), 2)
        sla = "Breached" if age > 90 else ("At Risk" if age > 60 else "On Track")
        refunds.append({
            "id": str(uuid.uuid4()),
            "case_no": f"RFD-{2025}{i:04d}",
            "district": d["name"], "division": d["division"],
            "type": R.choice(rtypes),
            "amount_lakh": amt,
            "age_days": age,
            "stage": R.choice(stages),
            "sla_status": sla,
            "officer": f"OFF-{R.randint(1,40):02d}",
            "beneficiary": f"RFD-{2025}{i:04d}",
            "clarification_cycles": R.randint(0, 4),
            "status": R.choice(["Pending", "Pending", "Pending", "Approved", "Paid", "Rejected"]),
            "created": (datetime(2025, 1, 1) + timedelta(days=R.randint(0, 300))).strftime("%Y-%m-%d"),
        })
    await db.refund_cases.insert_many([dict(x) for x in refunds])

    # ASR zones
    zones = []
    for i in range(40):
        d = R.choice(districts)
        asr = R.uniform(2500, 120000)
        market = asr * R.uniform(0.8, 1.9)
        div = round((market - asr) / asr * 100, 1)
        zones.append({
            "id": str(uuid.uuid4()),
            "zone_code": f"ASR-{d['name'][:3].upper()}-{i:03d}",
            "district": d["name"], "division": d["division"],
            "current_asr": round(asr, 0),
            "market_rate": round(market, 0),
            "divergence_pct": div,
            "transactions": R.randint(40, 1200),
            "comparable_count": R.randint(8, 90),
            "appreciation_1y": round(R.uniform(-4, 26), 1),
            "confidence": round(R.uniform(55, 96), 0),
            "recommendation": "Revise Up" if div > 25 else ("Revise Down" if div < -12 else "Hold"),
        })
    await db.asr_zones.insert_many([dict(x) for x in zones])

    # Citizen journey (single doc)
    funnel = [
        {"stage": "Information / Search", "count": 100000},
        {"stage": "Document Prep", "count": 84000},
        {"stage": "Online Data Entry", "count": 71000},
        {"stage": "Payment (Challan)", "count": 63500},
        {"stage": "Appointment Booking", "count": 58000},
        {"stage": "Office Visit", "count": 52500},
        {"stage": "Registration Complete", "count": 49000},
    ]
    frictions = []
    stgs = ["Search", "Data Entry", "Payment", "Appointment", "Office Visit"]
    issues = ["Errors", "Timeouts", "Abandonment", "Retries", "Grievances"]
    for st in stgs:
        for iss in issues:
            frictions.append({"stage": st, "issue": iss, "value": R.randint(5, 95)})
    csat_trend = [{"month": MONTHS[m], "csat": round(R.uniform(3.4, 4.5), 2),
                   "effort": round(R.uniform(2.1, 3.8), 2)} for m in range(12)]
    call_drivers = [{"driver": x, "calls": R.randint(400, 5200), "avoidable": round(R.uniform(20, 75), 0)}
                    for x in ["Payment Failure", "Appointment Help", "Status Enquiry",
                              "Document Query", "ASR / Valuation", "Refund Status", "Technical Error"]]
    languages = [{"lang": l, "share": s} for l, s in
                 [("Marathi", 58), ("Hindi", 22), ("English", 16), ("Other", 4)]]
    await db.citizen_journey.insert_one({
        "id": "statewide", "funnel": funnel, "frictions": frictions,
        "csat_trend": csat_trend, "call_drivers": call_drivers, "languages": languages,
    })
    from cj_journey_mart import ensure_cj_journey_mart
    await ensure_cj_journey_mart(force=force)
    await ensure_mis_facts(force=force)
    await ensure_metric_indexes()


HIGH_VALUE_CR = 1
HIGH_VALUE_INR = HIGH_VALUE_CR * 10_000_000
PROPERTY_TYPES = ["Residential", "Agricultural", "Commercial", "Industrial", "Other"]
DOCUMENT_TYPES = ["Sale Deed", "Gift", "Lease", "Mortgage", "Other"]
SERVICE_TYPES = ["Sale", "Gift", "Lease", "Mortgage", "Certified Copy"]
REJECT_REASONS = ["Incomplete docs", "Duty shortfall", "ID mismatch", "Jurisdiction", "Other"]
SLOTS = ["10:00–13:00", "13:00–16:00", "16:00–18:00"]
AGE_GROUPS = ["18-30", "31-45", "46-60", "60+"]
LAND_TYPES = ["Agricultural", "Non-Agricultural", "Mixed"]
MISSING_FIELD_NAMES = ["party_name", "property_address", "consideration", "survey_no", "aadhaar"]
INSPECTION_TEAMS = ["Team-A", "Team-B", "Team-C"]


def _age_bucket(days: int) -> str:
    if days <= 7:
        return "0–7"
    if days <= 30:
        return "8–30"
    if days <= 90:
        return "31–90"
    return "90+"


def _value_range(consideration: float) -> str:
    if consideration >= HIGH_VALUE_INR:
        return ">=1Cr"
    if consideration >= 5_000_000:
        return "50L-1Cr"
    return "<50L"


async def _mis_indexes():
    await db.registration_facts.create_index([("district", 1), ("fy", 1)])
    await db.registration_facts.create_index([("sro", 1), ("month", 1)])
    await db.registration_facts.create_index([("fy", 1), ("property_type", 1)])
    await db.appointment_slots.create_index([("sro", 1), ("date", 1), ("slot", 1)])


async def ensure_network_transactions(force: bool = False):
    """Project transacted edges into network_transactions. Does not invent fields."""
    n = await db.network_transactions.count_documents({})
    if n > 0 and not force:
        return
    if force:
        await db.network_transactions.delete_many({})
    nets = await db.fraud_networks.find(
        {}, {"_id": 0, "network_id": 1, "id": 1, "district": 1, "division": 1, "edges": 1},
    ).to_list(500)
    docs = project_network_transactions(nets)
    if docs:
        await db.network_transactions.insert_many(docs)


async def ensure_metric_indexes():
    """Read-path indexes for MetricService. Safe to call on every startup."""
    await db.districts.create_index("name")
    await db.districts.create_index("division")
    await db.sros.create_index("code")
    await db.sros.create_index([("district", 1), ("division", 1)])
    await db.risk_cases.create_index([("district", 1), ("risk_score", -1)])
    await db.risk_cases.create_index("division")
    await db.risk_cases.create_index("status")
    await db.refund_cases.create_index([("district", 1), ("stage", 1)])
    await db.fraud_networks.create_index("district")
    await db.fraud_networks.create_index("status")
    await db.network_transactions.create_index("network_id")
    await db.network_transactions.create_index("district")
    await db.cases.create_index([("metric", 1), ("updated_at", -1)])
    await db.revenue_series.create_index("id")
    await _mis_indexes()


async def ensure_mis_facts(force: bool = False):
    """Idempotent MIS fact mart — does not wipe districts/SROs."""
    await _mis_indexes()
    n_facts = await db.registration_facts.count_documents({})
    n_slots = await db.appointment_slots.count_documents({})
    if n_facts > 0 and n_slots > 0 and not force:
        await backfill_derived_marts()
        return
    if force:
        await db.registration_facts.delete_many({})
        await db.appointment_slots.delete_many({})

    districts = await db.districts.find({}, {"_id": 0}).to_list(200)
    sros = await db.sros.find({}, {"_id": 0}).to_list(500)
    if not districts or not sros:
        return

    rng = random.Random(42)
    by_district = {}
    for s in sros:
        by_district.setdefault(s["district"], []).append(s)

    facts = []
    for i in range(10000):
        d = rng.choice(districts)
        office = rng.choice(by_district.get(d["name"], sros))
        fy = "2025-26" if rng.random() < 0.55 else "2024-25"
        start_year = 2025 if fy == "2025-26" else 2024
        month_idx = rng.randint(0, 11)
        cal_year = start_year if month_idx >= 3 else start_year + 1
        month = MONTHS[month_idx]
        day = rng.randint(1, 28)
        date = datetime(cal_year, month_idx + 1, day)
        q = (month_idx % 12) // 3 + 1
        fy_q = ((month_idx - 3) % 12) // 3 + 1
        urban = "Urban" if d.get("tier1") or rng.random() < 0.35 else "Rural"
        consideration = rng.uniform(1e7, 8e7) if rng.random() < 0.09 else rng.uniform(2e5, 8e6)
        stamp = consideration * rng.uniform(0.045, 0.06)
        fee = consideration * rng.uniform(0.008, 0.014)
        cess = consideration * rng.uniform(0.003, 0.007)
        revenue = stamp + fee + cess
        rejected = rng.random() < 0.07
        pending = (not rejected) and rng.random() < 0.11
        completed = not rejected and not pending
        missing = rng.sample(MISSING_FIELD_NAMES, rng.randint(0, 2)) if rng.random() < 0.18 else []
        uv_flag = rng.random() < 0.08
        high_value = consideration >= HIGH_VALUE_INR
        wait = rng.randint(8, 120)
        completion_hours = rng.uniform(2, 72)
        age_days = rng.randint(0, 140) if pending else 0
        challan = revenue * rng.uniform(0.95, 1.02)
        defaced = challan * (1.0 if rng.random() < 0.82 else rng.uniform(0.4, 0.95))
        bank = challan * rng.uniform(0.92, 1.01)
        if defaced >= challan * 0.99:
            deface_status = "Full"
        elif defaced > 0:
            deface_status = "Partial"
        else:
            deface_status = "None"
        officer = f"OFF-{rng.randint(1, 40):02d}"
        slot = rng.choice(SLOTS)
        is_online = rng.random() < (0.72 if d.get("tier1") else 0.48)
        facts.append({
            "id": str(uuid.uuid4()),
            "fy": fy,
            "year": cal_year,
            "quarter": f"Q{fy_q}",
            "month": month,
            "date": date.strftime("%Y-%m-%d"),
            "division": d["division"],
            "district": d["name"],
            "sro": office["name"],
            "sro_code": office["code"],
            "urban_rural": urban,
            "block": f"{d['name'][:3].upper()}-B{rng.randint(1, 4)}",
            "municipality": rng.choice(["MC", "NP", "GP"]),
            "document_type": rng.choice(DOCUMENT_TYPES),
            "property_type": rng.choice(PROPERTY_TYPES),
            "land_type": rng.choice(LAND_TYPES),
            "service_type": rng.choice(SERVICE_TYPES),
            "officer": officer,
            "gender": rng.choice(["Female", "Male", "Male", "Other"]),
            "age_group": rng.choice(AGE_GROUPS),
            "joint_ownership": rng.random() < 0.28,
            "woman_owner": rng.random() < 0.34,
            "stamp_duty": round(stamp, 2),
            "reg_fee": round(fee, 2),
            "cess": round(cess, 2),
            "consideration": round(consideration, 2),
            "target_share": round(revenue * rng.uniform(1.02, 1.22), 2),
            "online": is_online,
            "rejected": rejected,
            "reject_reason": rng.choice(REJECT_REASONS) if rejected else None,
            "sla_ok": completed and rng.random() < 0.86,
            "wait_min": wait,
            "completion_hours": round(completion_hours, 1),
            "pending": pending,
            "age_days": age_days,
            "age_bucket": _age_bucket(age_days) if pending else None,
            "appointment_used": completed and rng.random() < 0.78,
            "slot": slot,
            "high_value": high_value,
            "uv_flag": uv_flag,
            "uv_exposure": round(consideration * rng.uniform(0.04, 0.12), 2) if uv_flag else 0,
            "litigation": rng.random() < 0.04,
            "mutated": completed and rng.random() < 0.61,
            "audit_open": rng.random() < 0.05,
            "audit_year": str(cal_year),
            "deficiency": rng.random() < 0.06,
            "inspection_extra_cr": round(rng.uniform(0.01, 0.4), 3) if rng.random() < 0.12 else 0,
            "inspection_team": rng.choice(INSPECTION_TEAMS),
            "challan_amt": round(challan, 2),
            "defaced_amt": round(defaced, 2),
            "bank_received": round(bank, 2),
            "bank_name": "GRAS" if is_online else "Counter",
            "deface_status": deface_status,
            "value_range": _value_range(consideration),
            "missing_field_count": len(missing),
            "missing_fields": missing,
            "population_proxy": 2_500_000 if d.get("tier1") else 800_000,
        })

    for start in range(0, len(facts), 1000):
        await db.registration_facts.insert_many(facts[start:start + 1000])

    slots = []
    start_d = datetime(2025, 4, 1)
    for office in sros:
        for day_off in range(0, 24, 2):
            dt = start_d + timedelta(days=day_off)
            for slot in SLOTS:
                offered = rng.randint(12, 40)
                used = int(offered * rng.uniform(0.55, 0.98))
                slots.append({
                    "id": str(uuid.uuid4()),
                    "sro": office["name"],
                    "sro_code": office["code"],
                    "district": office["district"],
                    "division": office["division"],
                    "date": dt.strftime("%Y-%m-%d"),
                    "slot": slot,
                    "offered": offered,
                    "used": used,
                })
    for start in range(0, len(slots), 1000):
        await db.appointment_slots.insert_many(slots[start:start + 1000])
    await _mis_indexes()
    await backfill_derived_marts()


def _pctl(vals: list, p: float):
    nums = sorted(float(v) for v in vals if v is not None)
    if not nums:
        return None
    idx = min(int(round((p / 100) * (len(nums) - 1))), len(nums) - 1)
    return round(nums[idx], 0)


async def backfill_derived_marts():
    """Derive wait_p95 / bank_name / beneficiary from existing marts (no new PII)."""
    waits = defaultdict(list)
    cursor = db.registration_facts.find({}, {"sro_code": 1, "wait_min": 1})
    async for doc in cursor:
        waits[doc.get("sro_code")].append(doc.get("wait_min"))
    for code, vals in waits.items():
        if not code:
            continue
        p95 = _pctl(vals, 95)
        if p95 is not None:
            await db.sros.update_one({"code": code}, {"$set": {"wait_p95": p95}})
    await db.registration_facts.update_many(
        {"online": True, "$or": [{"bank_name": {"$exists": False}}, {"bank_name": None}]},
        {"$set": {"bank_name": "GRAS"}},
    )
    await db.registration_facts.update_many(
        {"online": {"$ne": True}, "$or": [{"bank_name": {"$exists": False}}, {"bank_name": None}]},
        {"$set": {"bank_name": "Counter"}},
    )
    async for r in db.refund_cases.find({"$or": [{"beneficiary": {"$exists": False}}, {"beneficiary": None}]}, {"case_no": 1}):
        await db.refund_cases.update_one({"_id": r["_id"]}, {"$set": {"beneficiary": r.get("case_no")}})
    await db.connector_status.update_many(
        {"http_requests": {"$exists": False}},
        {"$set": {"http_requests": 0, "http_5xx": 0}},
    )
