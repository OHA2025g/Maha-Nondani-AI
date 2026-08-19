"""Unify SRO filter tokens: office code (PUN-019) and MIS label (Pune SRO 1)."""
from __future__ import annotations

# Demo SRO user office is Haveli; seed names are "{district} SRO {i}".
DEMO_OFFICE_ALIASES = {
    "Haveli No. 1, Pune": "Pune SRO 1",
}


def _canonical_office_token(token: str) -> str:
    return DEMO_OFFICE_ALIASES.get(token, token)


def sro_tokens(offices: list | None, token: str | None) -> list[str]:
    raw = (token or "").strip()
    if not raw:
        return []
    mapped = _canonical_office_token(raw)
    out = [raw]
    if mapped != raw:
        out.append(mapped)
    for s in offices or []:
        code = (s.get("code") or "").strip()
        name = (s.get("name") or "").strip()
        if raw == code or raw == name or mapped == code or mapped == name:
            if code and code not in out:
                out.append(code)
            if name and name not in out:
                out.append(name)
            break
    return out


def office_for_token(offices: list | None, token: str | None) -> dict | None:
    raw = (token or "").strip()
    if not raw:
        return None
    mapped = _canonical_office_token(raw)
    for s in offices or []:
        if raw == (s.get("code") or "") or raw == (s.get("name") or "") or mapped == (s.get("code") or "") or mapped == (s.get("name") or ""):
            return s
    return None


def sro_mongo_or(aliases: list[str]) -> dict:
    vals = [a for a in aliases if a]
    if not vals:
        return {}
    return {"$or": [{"sro": {"$in": vals}}, {"sro_code": {"$in": vals}}]}


def sro_option_rows(offices: list | None) -> list[dict]:
    rows = []
    for s in offices or []:
        code = s.get("code")
        name = s.get("name") or code
        if not code:
            continue
        rows.append({"value": code, "label": f"{name} ({code})"})
    rows.sort(key=lambda r: r["label"])
    return rows
