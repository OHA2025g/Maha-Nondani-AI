"""Registry validation — duplicate IDs, aliases, domains, visuals, related refs."""
from __future__ import annotations

import json
import re
from pathlib import Path

from config.kpi_governance import (
    ALLOWED_DIMENSIONS,
    ALLOWED_DOMAINS,
    ALLOWED_DRILL,
    ALLOWED_UNITS,
    ALLOWED_VISUALS,
    COLLISIONS,
    FIELD_ALIASES,
    family_for,
)
from metric_registry import (
    ALIASES,
    EXTRA_CATALOG,
    get_governed_metric,
    is_known,
    known_ids,
    resolve_metric_id,
)
from metrics import METRIC_CATALOG
from semantic.validate import validate_semantic

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
INVENTORY = REPO / "docs" / "kpi-intelligence" / "dashboard_metric_inventory.json"


def _alias_cycles() -> list[str]:
    issues = []
    for start in ALIASES:
        seen: list[str] = []
        cur = start
        while cur in ALIASES:
            if cur in seen:
                issues.append(f"cyclic alias: {' -> '.join(seen + [cur])}")
                break
            seen.append(cur)
            cur = ALIASES[cur]
    return issues


def validate_registry() -> list[str]:
    """Return a list of governance issues. Empty means pass."""
    issues: list[str] = []
    ids = known_ids()
    if len(ids) != len(set(ids)):
        issues.append("duplicate canonical IDs in known_ids()")

    catalog_keys = list(METRIC_CATALOG)
    if len(catalog_keys) != len(set(catalog_keys)):
        issues.append("duplicate keys in METRIC_CATALOG")

    overlap = set(METRIC_CATALOG) & set(EXTRA_CATALOG)
    if overlap:
        issues.append(f"EXTRA_CATALOG collides with catalog: {sorted(overlap)}")

    for mid in ids:
        rec = get_governed_metric(mid)
        if not rec.get("label") and not rec.get("name") and not rec.get("short_name"):
            issues.append(f"{mid}: missing name")
        unit = rec.get("unit") or rec.get("format")
        if unit not in ALLOWED_UNITS:
            issues.append(f"{mid}: invalid unit {unit!r}")
        domain = rec.get("domain")
        if domain not in ALLOWED_DOMAINS:
            issues.append(f"{mid}: unknown domain {domain!r}")
        fam = rec.get("family") or family_for(mid)
        if fam not in ALLOWED_DOMAINS and fam != "ASR":
            issues.append(f"{mid}: unknown family {fam!r}")
        for dim in rec.get("dimensions") or []:
            if dim not in ALLOWED_DIMENSIONS:
                issues.append(f"{mid}: unknown dimension {dim}")
        vis = [rec.get("primary_visual"), *(rec.get("secondary_visuals") or [])]
        vis += rec.get("page_modules") or []
        for v in vis:
            if v and v not in ALLOWED_VISUALS:
                issues.append(f"{mid}: invalid visual {v}")
        for lvl in rec.get("drill_hierarchy") or []:
            if lvl not in ALLOWED_DRILL:
                issues.append(f"{mid}: invalid drill level {lvl}")
        for rel in rec.get("related_metrics") or []:
            if not is_known(rel):
                issues.append(f"{mid}: unknown related metric {rel}")
        for rel in rec.get("driver_metrics") or []:
            if rel and not is_known(rel):
                issues.append(f"{mid}: unknown driver metric {rel}")
        for rel in rec.get("dependent_metrics") or []:
            if rel and not is_known(rel):
                issues.append(f"{mid}: unknown dependent metric {rel}")

    issues.extend(validate_semantic(set(ids)))

    issues.extend(_alias_cycles())
    for alias, target in ALIASES.items():
        if alias in METRIC_CATALOG or alias in EXTRA_CATALOG:
            issues.append(f"alias {alias} shadows a canonical ID")
        resolved = resolve_metric_id(target, log_alias=False)
        if not is_known(resolved):
            issues.append(f"broken alias {alias} -> {target} -> {resolved}")

    for field, meta in FIELD_ALIASES.items():
        can = meta["canonical"]
        if not is_known(can):
            issues.append(f"FIELD_ALIASES {field} -> unknown {can}")
        if ALIASES.get(field) != can:
            issues.append(f"FIELD_ALIASES {field} not wired in ALIASES")

    collision_ids = {c["id"] for c in COLLISIONS}
    for cid in collision_ids:
        if cid not in METRIC_CATALOG and cid not in EXTRA_CATALOG:
            issues.append(f"collision documents unknown id {cid}")

    return issues


def dashboard_inventory_unresolved() -> list[str]:
    if not INVENTORY.exists():
        return [f"missing inventory {INVENTORY}"]
    doc = json.loads(INVENTORY.read_text())
    missing = []
    for card in doc.get("cards") or []:
        mid = card.get("metric_id")
        if not mid:
            nearest = card.get("nearest_metric_id")
            if nearest and not is_known(resolve_metric_id(nearest, log_alias=False)):
                missing.append(f"{card.get('page')}: nearest {nearest} unknown")
            continue
        try:
            can = resolve_metric_id(mid, log_alias=False)
        except ValueError as exc:
            missing.append(f"{card.get('page')} {mid}: {exc}")
            continue
        if not is_known(can):
            missing.append(f"{card.get('page')} {mid} -> {can} unknown")
    return missing


def mis_ids_unresolved() -> list[str]:
    text = (ROOT / "mis.py").read_text()
    ids = re.findall(r'"id":\s*"(REV-\d+|REG-\d+|SRV-\d+|PEN-\d+|CAP-\d+|RSK-\d+|PAY-\d+|DQA-\d+|PEAK-01|SRO-[A-Z]+)"', text)
    missing = []
    for mid in ids:
        can = resolve_metric_id(mid, log_alias=False)
        if not is_known(can):
            missing.append(mid)
    return missing


def frontend_dashboard_fields_unresolved() -> list[str]:
    text = (REPO / "frontend" / "src" / "lib" / "metricLinks.js").read_text()
    missing = []
    for m in re.finditer(r"(\w+):\s*\"([A-Z]+-\d+|[A-Z]+-[A-Z]+)\"", text):
        field, mid = m.group(1), m.group(2)
        if field in ("forecast", "risk", "fraud", "office", "refund", "citizen", "asr"):
            continue
        if field not in ALIASES and field not in FIELD_ALIASES:
            missing.append(f"dashboard field {field} ({mid}) has no alias")
        can = resolve_metric_id(mid, log_alias=False)
        if not is_known(can):
            missing.append(f"dashboard field {field} target {mid} unknown")
    return missing
