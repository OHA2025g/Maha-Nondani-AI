"""Organisation hierarchy and row-level RBAC scoping."""
from __future__ import annotations

from fastapi import Header, HTTPException

# Seeded officer jurisdiction map (email → scope)
USER_JURISDICTION = {
    "admin@maha-nondani.gov.in": {"role": "IGR-HQ", "division": None, "district": None, "office": None},
    "dig@maha-nondani.gov.in": {"role": "DIG", "division": "Pune", "district": None, "office": None},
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


def effective_scope(user: dict, perspective: str | None = None) -> dict:
    """IGR-HQ may simulate another role via X-Perspective header; others stay locked."""
    base = jurisdiction_for_user(user)
    native_role = user.get("role") or base["role"]
    if native_role == "IGR-HQ" and perspective and perspective in ("IGR-HQ", "DIG", "JDR", "SRO"):
        if perspective == "IGR-HQ":
            return {"role": "IGR-HQ", "division": None, "district": None, "office": None}
        if perspective == "DIG":
            return {"role": "DIG", "division": "Pune", "district": None, "office": None}
        if perspective == "JDR":
            return {"role": "JDR", "division": "Pune", "district": "Pune", "office": None}
        return {"role": "SRO", "division": "Pune", "district": "Pune", "office": "Haveli No. 1, Pune"}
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


def parse_perspective(x_perspective: str | None = Header(default=None, alias="X-Perspective")) -> str | None:
    return x_perspective
