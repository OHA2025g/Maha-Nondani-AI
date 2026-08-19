"""Organisation hierarchy and row-level RBAC scoping."""
from __future__ import annotations

from fastapi import Header, HTTPException
from sro_scope import office_for_token

IGR_DIVISIONS = (
    "Konkan", "Pune", "Nashik", "Ch. Sambhajinagar", "Amravati", "Nagpur",
)

# Same district list as backend/seed.py DIVISIONS — do not invent names.
IGR_DIVISION_DISTRICTS = {
    "Konkan": ["Mumbai City", "Mumbai Suburban", "Thane", "Palghar", "Raigad", "Ratnagiri", "Sindhudurg"],
    "Pune": ["Pune", "Satara", "Sangli", "Solapur", "Kolhapur"],
    "Nashik": ["Nashik", "Dhule", "Nandurbar", "Jalgaon", "Ahmednagar"],
    "Ch. Sambhajinagar": ["Ch. Sambhajinagar", "Jalna", "Beed", "Latur", "Dharashiv", "Nanded", "Parbhani", "Hingoli"],
    "Amravati": ["Amravati", "Akola", "Yavatmal", "Buldhana", "Washim"],
    "Nagpur": ["Nagpur", "Wardha", "Bhandara", "Gondia", "Chandrapur", "Gadchiroli"],
}
IGR_DISTRICT_DIVISION = {
    name: div for div, names in IGR_DIVISION_DISTRICTS.items() for name in names
}


class ParsedPerspective(str):
    """X-Perspective string that also carries HQ preview headers (ContextVar is not request-safe)."""

    preview_division: str | None
    preview_district: str | None
    preview_office: str | None

    def __new__(
        cls,
        role: str | None,
        division: str | None = None,
        district: str | None = None,
        office: str | None = None,
    ):
        inst = str.__new__(cls, role or "")
        inst.preview_division = division if division in IGR_DIVISIONS else None
        inst.preview_district = district if district in IGR_DISTRICT_DIVISION else None
        inst.preview_office = (office or "").strip() or None
        return inst


def _default_sro_office(district: str) -> str:
    if district == "Pune":
        return "Haveli No. 1, Pune"
    return f"{district} SRO 1"


def hq_division_preview_scope(user: dict, division: str | None) -> dict | None:
    """IGR-HQ may preview one division as DIG grain without changing JWT role."""
    if (user.get("role") == "IGR-HQ" and division and division in IGR_DIVISIONS):
        return {"role": "DIG", "division": division, "district": None, "office": None}
    return None


def hq_district_preview_scope(user: dict, district: str | None) -> dict | None:
    """IGR-HQ may preview one district as JDR grain without changing JWT role."""
    if user.get("role") == "IGR-HQ" and district and district in IGR_DISTRICT_DIVISION:
        return {
            "role": "JDR",
            "division": IGR_DISTRICT_DIVISION[district],
            "district": district,
            "office": None,
        }
    return None


def hq_sro_preview_scope(user: dict, district: str | None = None, office: str | None = None) -> dict | None:
    """IGR-HQ may preview one office as SRO grain without changing JWT role."""
    if user.get("role") != "IGR-HQ":
        return None
    dist = district if district in IGR_DISTRICT_DIVISION else None
    off = (office or "").strip() or None
    if not dist or not off:
        return None
    return {
        "role": "SRO",
        "division": IGR_DISTRICT_DIVISION[dist],
        "district": dist,
        "office": off,
    }


def hq_query_preview_scope(
    user: dict,
    division: str | None = None,
    district: str | None = None,
    office: str | None = None,
) -> dict | None:
    if office:
        scoped = hq_sro_preview_scope(user, district, office)
        if scoped:
            return scoped
    return hq_district_preview_scope(user, district) or hq_division_preview_scope(user, division)


# Seeded officer jurisdiction map (email → scope)
USER_JURISDICTION = {
    "admin@maha-nondani.gov.in": {"role": "IGR-HQ", "division": None, "district": None, "office": None},
    "dig@maha-nondani.gov.in": {"role": "DIG", "division": "Pune", "district": None, "office": None},
    "dig.konkan@maha-nondani.gov.in": {"role": "DIG", "division": "Konkan", "district": None, "office": None},
    "dig.nashik@maha-nondani.gov.in": {"role": "DIG", "division": "Nashik", "district": None, "office": None},
    "dig.chhatrapati@maha-nondani.gov.in": {"role": "DIG", "division": "Ch. Sambhajinagar", "district": None, "office": None},
    "dig.amravati@maha-nondani.gov.in": {"role": "DIG", "division": "Amravati", "district": None, "office": None},
    "dig.nagpur@maha-nondani.gov.in": {"role": "DIG", "division": "Nagpur", "district": None, "office": None},
    "jdr@maha-nondani.gov.in": {"role": "JDR", "division": "Pune", "district": "Pune", "office": None},
    "sro@maha-nondani.gov.in": {"role": "SRO", "division": "Pune", "district": "Pune", "office": "Haveli No. 1, Pune"},
}

PERMISSIONS = {
    "IGR-HQ": {"*": ["read", "write", "assign", "export", "admin"]},
    "DIG": {
        "executive": ["read", "export", "assign"],
        "forecast": ["read", "export"],
        "risk": ["read", "write", "assign", "export"],
        "fraud": ["read", "write", "assign", "export"],
        "office": ["read", "export"],
        "refund": ["read", "assign", "export"],
        "citizen": ["read", "export"],
        "asr": ["read", "export"],
        "cases": ["read", "write", "assign"],
        "copilot": ["read", "write"],
    },
    "JDR": {
        "executive": ["read", "export"],
        "forecast": ["read"],
        "risk": ["read", "write", "assign", "export"],
        "fraud": ["read", "assign", "export"],
        "office": ["read", "export"],
        "refund": ["read", "write", "assign", "export"],
        "citizen": ["read", "export"],
        "asr": ["read", "export"],
        "cases": ["read", "write", "assign"],
        "copilot": ["read", "write"],
    },
    "SRO": {
        "executive": ["read"],
        "forecast": ["read"],
        "risk": ["read", "write"],
        "fraud": ["read"],
        "office": ["read", "export"],
        "refund": ["read", "write"],
        "citizen": ["read"],
        "asr": ["read"],
        "cases": ["read", "write"],
        "copilot": ["read", "write"],
    },
}


def jurisdiction_for_user(user: dict) -> dict:
    email = (user.get("email") or "").lower()
    if email in USER_JURISDICTION:
        return dict(USER_JURISDICTION[email])
    role = user.get("role") or "SRO"
    office = user.get("office")
    return {
        "role": role,
        "division": None if role == "IGR-HQ" else _guess_division(office),
        "district": None if role in ("IGR-HQ", "DIG") else _guess_district(office),
        "office": office if role == "SRO" else None,
    }


def _guess_division(office: str | None) -> str | None:
    if not office:
        return "Pune"
    for d in ("Konkan", "Pune", "Nashik", "Amravati", "Nagpur", "Ch. Sambhajinagar"):
        if d.lower() in office.lower():
            return d
    return "Pune"


def _guess_district(office: str | None) -> str | None:
    if not office:
        return "Pune"
    if "pune" in office.lower():
        return "Pune"
    return office.split(",")[0].strip() if office else "Pune"


def effective_scope(
    user: dict,
    perspective: str | None = None,
    preview_division: str | None = None,
    preview_district: str | None = None,
    preview_office: str | None = None,
) -> dict:
    """IGR-HQ may simulate another role via X-Perspective; grain via X-Division / X-District / X-Office."""
    base = jurisdiction_for_user(user)
    native_role = user.get("role") or base["role"]
    header_div = preview_division if preview_division in IGR_DIVISIONS else getattr(perspective, "preview_division", None)
    if header_div not in IGR_DIVISIONS:
        header_div = None
    header_dist = preview_district if preview_district in IGR_DISTRICT_DIVISION else getattr(perspective, "preview_district", None)
    if header_dist not in IGR_DISTRICT_DIVISION:
        header_dist = None
    header_office = preview_office or getattr(perspective, "preview_office", None)
    role_view = None if perspective is None or perspective == "" else str(perspective)
    if native_role == "IGR-HQ" and role_view and role_view in ("IGR-HQ", "DIG", "JDR", "SRO"):
        if role_view == "IGR-HQ":
            return {"role": "IGR-HQ", "division": None, "district": None, "office": None}
        if role_view == "DIG":
            return {"role": "DIG", "division": header_div or "Pune", "district": None, "office": None}
        dist = header_dist or "Pune"
        division = IGR_DISTRICT_DIVISION[dist]
        if role_view == "JDR":
            return {"role": "JDR", "division": division, "district": dist, "office": None}
        office = header_office or _default_sro_office(dist)
        return {"role": "SRO", "division": division, "district": dist, "office": office}
    return base


def can(user: dict, module: str, action: str = "read") -> bool:
    role = user.get("role") or "SRO"
    perms = PERMISSIONS.get(role, {})
    if "*" in perms and action in perms["*"]:
        return True
    return action in perms.get(module, [])


def require_perm(user: dict, module: str, action: str = "read"):
    if not can(user, module, action):
        raise HTTPException(status_code=403, detail=f"Permission denied: {module}:{action}")


def filter_districts(districts: list, scope: dict) -> list:
    role = scope.get("role")
    if role == "IGR-HQ" or not role:
        return districts
    if role == "DIG" and scope.get("division"):
        return [d for d in districts if d.get("division") == scope["division"]]
    if role in ("JDR", "SRO") and scope.get("district"):
        return [d for d in districts if d.get("name") == scope["district"]]
    return districts


def filter_sros(sros: list, scope: dict) -> list:
    role = scope.get("role")
    if role == "IGR-HQ" or not role:
        return sros
    if role == "DIG" and scope.get("division"):
        return [s for s in sros if s.get("division") == scope["division"]]
    if role == "JDR" and scope.get("district"):
        return [s for s in sros if s.get("district") == scope["district"]]
    if role == "SRO" and scope.get("office"):
        hit = office_for_token(sros, scope["office"])
        if hit:
            return [hit]
        return [s for s in sros if s.get("name") == scope["office"] or scope["office"] in (s.get("name") or "")]
    if role == "SRO" and scope.get("district"):
        return [s for s in sros if s.get("district") == scope["district"]]
    return sros


def filter_by_district_field(rows: list, scope: dict, field: str = "district") -> list:
    role = scope.get("role")
    if role == "IGR-HQ" or not role:
        return rows
    if role == "DIG" and scope.get("division"):
        return [r for r in rows if r.get("division") == scope["division"]]
    if role in ("JDR", "SRO") and scope.get("district"):
        return [r for r in rows if r.get(field) == scope["district"] or r.get("name") == scope["district"]]
    return rows


def parse_perspective(
    x_perspective: str | None = Header(default=None, alias="X-Perspective"),
    x_division: str | None = Header(default=None, alias="X-Division"),
    x_district: str | None = Header(default=None, alias="X-District"),
    x_office: str | None = Header(default=None, alias="X-Office"),
) -> str | None:
    if (
        x_perspective is None
        and x_division not in IGR_DIVISIONS
        and x_district not in IGR_DISTRICT_DIVISION
        and not (x_office or "").strip()
    ):
        return None
    return ParsedPerspective(x_perspective, x_division, x_district, x_office)
