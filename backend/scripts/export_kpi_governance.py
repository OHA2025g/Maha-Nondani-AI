#!/usr/bin/env python3
"""Export governed KPI crosswalk JSON and markdown dictionaries from the registry."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from config.kpi_governance import COLLISIONS, FAMILIES, FIELD_ALIASES, family_for  # noqa: E402
from metric_registry import ALIASES, EXTRA_CATALOG, get_governed_metric, known_ids  # noqa: E402
from metrics import METRIC_CATALOG, METRIC_VERSION  # noqa: E402

OUT_JSON = ROOT / "backend" / "config" / "kpi_crosswalk.json"
OUT_MASTER = ROOT / "docs" / "kpi-intelligence" / "KPI_MASTER_REGISTRY.md"
OUT_DICT = ROOT / "docs" / "kpi-intelligence" / "KPI_DATA_DICTIONARY.md"
OUT_CROSS = ROOT / "docs" / "kpi-intelligence" / "KPI_CROSSWALK.md"


def _row(mid: str) -> dict:
    rec = get_governed_metric(mid)
    aliases = [a for a, t in ALIASES.items() if t == mid]
    collision = next((c for c in COLLISIONS if c["id"] == mid), None)
    return {
        "canonical_id": mid,
        "current_id": mid,
        "legacy_ids": aliases,
        "metric_name": rec.get("name") or rec.get("label"),
        "domain": rec.get("domain"),
        "family": rec.get("family") or family_for(mid),
        "source_file": "backend/metrics.py" if mid in METRIC_CATALOG else "backend/metric_registry.py EXTRA_CATALOG",
        "formula": rec.get("formula"),
        "unit": rec.get("unit"),
        "current_usage": "catalog+workspace+MIS" if mid in METRIC_CATALOG else "MIS extra",
        "canonical_decision": (collision or {}).get("canonical_decision", "retain_catalog_id"),
        "migration_decision": (collision or {}).get("migration_decision", "keep_id"),
        "aliases": aliases,
        "deprecated": False,
        "experimental": mid in EXTRA_CATALOG,
        "notes": (collision or {}).get("evidence") or "",
        "collision_status": (collision or {}).get("status"),
    }


def build_crosswalk_json() -> dict:
    field_rows = []
    for field, meta in sorted(FIELD_ALIASES.items()):
        field_rows.append({
            "canonical_id": meta["canonical"],
            "current_id": field,
            "legacy_id": field,
            "metric_name": get_governed_metric(meta["canonical"]).get("name"),
            "domain": get_governed_metric(meta["canonical"]).get("domain"),
            "source_file": meta.get("source"),
            "formula": get_governed_metric(meta["canonical"]).get("formula"),
            "unit": get_governed_metric(meta["canonical"]).get("unit"),
            "current_usage": "dashboard_field_alias",
            "canonical_decision": "alias_to_catalog",
            "migration_decision": "resolve_via_ALIASES",
            "alias": field,
            "deprecated": True,
            "semantic_gap": bool(meta.get("semantic_gap")),
            "notes": meta.get("notes") or "",
        })
    return {
        "metric_version": METRIC_VERSION,
        "families": FAMILIES,
        "collisions": COLLISIONS,
        "canonical_metrics": [_row(mid) for mid in known_ids()],
        "legacy_aliases": field_rows,
    }


def write_master(metrics: list[dict]) -> None:
    lines = [
        "# KPI master registry",
        "",
        f"Generated from `METRIC_CATALOG` + `EXTRA_CATALOG` (`{METRIC_VERSION}`). Do not hand-edit IDs; change `backend/metrics.py` or `backend/metric_registry.py`.",
        "",
        "| ID | Name | Family | Domain | Module | Unit | Certified | Experimental | Formula |",
        "|----|------|--------|--------|--------|------|-----------|--------------|---------|",
    ]
    for mid in known_ids():
        rec = get_governed_metric(mid)
        lines.append(
            f"| {mid} | {rec.get('name')} | {rec.get('family')} | {rec.get('domain')} | {rec.get('module')} | {rec.get('unit')} | {rec.get('certification_status')} | {rec.get('experimental')} | {rec.get('formula')} |"
        )
    OUT_MASTER.write_text("\n".join(lines) + "\n")


def write_dictionary() -> None:
    OUT_DICT.write_text(
        """# KPI data dictionary

Field definitions for governed metric records (`get_governed_metric`).

| Field | Meaning |
|-------|---------|
| id / canonical_id | Governed identifier (`REV-06`). Catalog keys are never silently renamed. |
| aliases / deprecated_aliases | Incoming legacy field names and display labels |
| requested_id | Path parameter before alias resolve |
| name / short_name / label | Display name from catalog |
| description / formula | Documented calculation (PDF dictionary). Not invented in this program. |
| numerator / denominator | Split from formula when `/` is present |
| unit / format | ₹ Cr, %, count, days, index, … |
| domain | ID prefix (REV, REG, ZONE, PEAK, SRO, …) |
| family | Governed family (ASR wraps ZONE/PEER/AREA) |
| module | RBAC module (`executive`, `risk`, `refund`, …) |
| workspace | Primary executive workspace when listed |
| aggregation / grain | How the snapshot rolls up |
| dimensions / default_dimensions | Allowed filters |
| drill_hierarchy | state → division → district → sro → entity |
| source_systems / source_datasets | Lineage (districts, revenue_series, registration_facts) |
| refresh_frequency / as_of | Staleness contract |
| target_definition / status_thresholds / directionality | Status bands |
| primary_visual / secondary_visuals / page_modules | MetricDetail sections |
| owner / technical_owner / data_steward | Accountability |
| certification_status | Phase A certify freeze membership |
| metric_version / effective_from / effective_to | `pdf-dict-v1` until a signed bump |
| related_metrics / driver_metrics / dependent_metrics | Graph of peers |
| permissions / pii_classification | RBAC + data class |
| active / experimental / deprecated | Lifecycle |

Value grain: district mart unless MIS `registration_facts` is used for extras.

Collisions (same ID, different meaning) are **not** merged. See `KPI_CROSSWALK.md` and `backend/config/kpi_crosswalk.json`.
"""
    )


def write_crosswalk(doc: dict) -> None:
    lines = [
        "# KPI crosswalk",
        "",
        f"Metric version: `{doc['metric_version']}`. Catalog IDs were **not renamed**.",
        "",
        "## Canonical families",
        "",
        "| Family | Name | Notes |",
        "|--------|------|-------|",
    ]
    for fid, meta in FAMILIES.items():
        lines.append(f"| {fid} | {meta['name']} | {meta.get('note') or meta.get('parent') or ''} |")
    lines += [
        "",
        "## Same ID, different meaning (never silently merged)",
        "",
        "| ID | Status | Canonical decision | Migration |",
        "|----|--------|--------------------|-----------|",
    ]
    for c in COLLISIONS:
        lines.append(f"| {c['id']} | {c['status']} | {c['canonical_decision']} | {c['migration_decision']} |")
    lines += [
        "",
        "### Collision evidence",
        "",
    ]
    for c in COLLISIONS:
        lines.append(f"#### {c['id']}")
        lines.append("")
        for s in c.get("senses") or []:
            lines.append(f"- `{s.get('source')}`: {s.get('meaning')} ({s.get('unit') or 'n/a'})")
        lines.append(f"- Evidence: {c.get('evidence')}")
        lines.append("")
    lines += [
        "## Dashboard / API field aliases (legacy → canonical)",
        "",
        "| Legacy ID | Canonical ID | Semantic gap? | Source | Notes |",
        "|-----------|--------------|---------------|--------|-------|",
    ]
    for field, meta in sorted(FIELD_ALIASES.items()):
        gap = "yes" if meta.get("semantic_gap") else "no"
        notes = (meta.get("notes") or "").replace("|", "/")
        lines.append(f"| `{field}` | {meta['canonical']} | {gap} | {meta.get('source')} | {notes} |")
    lines += [
        "",
        "## MIS extras (not in PDF catalog)",
        "",
        "| ID | Name | Decision |",
        "|----|------|----------|",
        "| PEAK-01 | Seasonal Peak Index | Experimental extra; keep ID; unit conflict governed |",
        "| SRO-REV | Top SRO Revenue | Experimental ranking output |",
        "| SRO-GROWTH | Top SRO Growth | Experimental ranking output |",
        "| SRO-LOW | Low-performing SRO Achievement | Experimental ranking output |",
        "",
        "## Migration rule",
        "",
        "URLs and `GET /api/metrics/{id}` resolve aliases via `resolve_metric_id`. Existing dashboard field keys on `/api/executive/overview` stay. A breaking rename requires `pdf-dict-v2` plus certify fixture freeze.",
        "",
    ]
    OUT_CROSS.write_text("\n".join(lines))


def main() -> None:
    doc = build_crosswalk_json()
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(doc, indent=2) + "\n")
    write_master(doc["canonical_metrics"])
    write_dictionary()
    write_crosswalk(doc)
    print("wrote", OUT_JSON, "metrics", len(doc["canonical_metrics"]), "aliases", len(doc["legacy_aliases"]))


if __name__ == "__main__":
    main()
