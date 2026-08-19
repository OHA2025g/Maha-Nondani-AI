#!/usr/bin/env python3
"""Export dimension / visual / drill registries from the semantic layer."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from metric_registry import get_governed_metric, known_ids  # noqa: E402
from semantic.dimensions import DIMENSIONS, EXCLUDED  # noqa: E402
from semantic.drill import ENTITIES, FAMILY_DRILL, METRIC_DRILL_OVERRIDES, drill_for  # noqa: E402
from semantic.filters import FAMILY_FILTERS, METRIC_FILTER_OVERRIDES, filters_for  # noqa: E402
from semantic.relations import EDGES  # noqa: E402
from semantic.visuals import FAMILY_VISUALS, VISUAL_TYPES, visuals_for  # noqa: E402

OUT_JSON = ROOT / "backend" / "config" / "kpi_semantic.json"
OUT_DIM = ROOT / "docs" / "kpi-intelligence" / "FILTER_DIMENSION_REGISTRY.md"
OUT_VIS = ROOT / "docs" / "kpi-intelligence" / "KPI_VISUAL_REGISTRY.md"
OUT_DRILL = ROOT / "docs" / "kpi-intelligence" / "KPI_DRILL_REGISTRY.md"


def _pack() -> dict:
    metrics = {}
    for mid in known_ids():
        rec = get_governed_metric(mid)
        metrics[mid] = {
            "filters": filters_for(mid),
            "visuals": visuals_for(mid),
            "drill": drill_for(mid),
            "relations": rec.get("relation_edges") or [],
            "format_token": rec.get("format_token"),
            "permissions": rec.get("permissions"),
            "source_systems": rec.get("source_systems"),
            "source_datasets": rec.get("source_datasets"),
        }
    return {
        "dimensions": DIMENSIONS,
        "excluded_dimensions": EXCLUDED,
        "family_filters": FAMILY_FILTERS,
        "metric_filter_overrides": METRIC_FILTER_OVERRIDES,
        "visual_types": VISUAL_TYPES,
        "family_visuals": FAMILY_VISUALS,
        "family_drill": FAMILY_DRILL,
        "metric_drill_overrides": METRIC_DRILL_OVERRIDES,
        "entities": ENTITIES,
        "relations": [{"from": a, "type": r, "to": b} for a, r, b in EDGES],
        "metrics": metrics,
    }


def write_dimensions(doc: dict) -> None:
    lines = [
        "# Filter / dimension registry",
        "",
        "Governed dimensions only. A dimension is listed if a project mart, API query param, or seed field supports it.",
        "Source of truth: `backend/semantic/dimensions.py` + `backend/semantic/filters.py`.",
        "",
        "## Included dimensions",
        "",
        "| id | Name | Query key | Field | Type | Sources |",
        "|----|------|-----------|-------|------|---------|",
    ]
    for did, spec in doc["dimensions"].items():
        src = ", ".join(spec.get("sources") or [])
        lines.append(
            f"| `{did}` | {spec.get('name')} | `{spec.get('query_key')}` | `{spec.get('field')}` | {spec.get('type')} | {src} |"
        )
    lines += [
        "",
        "## Explicitly excluded (no project data)",
        "",
        "| Candidate | Reason |",
        "|-----------|--------|",
    ]
    for name, reason in doc["excluded_dimensions"].items():
        lines.append(f"| {name} | {reason} |")
    lines += [
        "",
        "## Family default filter packs",
        "",
        "Every metric declares **supported**, **default**, **required**, **hidden**, and **scope_restrictions**.",
        "",
        "| Family | Supported | Default | Required | Hidden | Scope |",
        "|--------|-----------|---------|----------|--------|-------|",
    ]
    for fam, pack in doc["family_filters"].items():
        lines.append(
            f"| {fam} | {', '.join(pack['supported'])} | {', '.join(pack['default'])} | "
            f"{', '.join(pack['required'])} | {', '.join(pack['hidden'])} | {', '.join(pack['scope_restrictions'])} |"
        )
    lines += [
        "",
        "## Metric overrides",
        "",
        "| Metric | Supported filters |",
        "|--------|-------------------|",
    ]
    for mid, pack in doc["metric_filter_overrides"].items():
        lines.append(f"| `{mid}` | {', '.join(pack['supported'])} |")
    lines += [
        "",
        "Machine-readable pack: `backend/config/kpi_semantic.json`.",
        "Runtime: `get_governed_metric(id).filters`.",
        "",
    ]
    OUT_DIM.write_text("\n".join(lines), encoding="utf-8")


def write_visuals(doc: dict) -> None:
    lines = [
        "# KPI visual registry",
        "",
        "Visual types already in the frontend (recharts, MaharashtraMap, NetworkGraph, DataTable, KpiCard).",
        "CIT journey Sankey is `frontend/src/components/viz/Sankey.jsx` (consecutive funnel counts). Boxplot is a P50–P90 range from the SRO mart, not fabricated quartiles.",
        "Source: `backend/semantic/visuals.py`.",
        "",
        "## Visual types",
        "",
        "| Type | Component | Library |",
        "|------|-----------|---------|",
    ]
    for name, spec in doc["visual_types"].items():
        lines.append(f"| `{name}` | {spec['component']} | {spec['lib']} |")
    lines += [
        "",
        "## Family templates",
        "",
        "Each metric instantiates the family template with `visual_id = {metric_id}:{template_id}`.",
        "Empty state: show `MetricEmptyState`; do not invent zeros.",
        "",
        "| Family | visual_id | type | purpose | query | x | y | drill | comparison |",
        "|--------|-----------|------|---------|-------|---|---|-------|------------|",
    ]
    for fam, rows in doc["family_visuals"].items():
        for row in rows:
            lines.append(
                f"| {fam} | `{row['visual_id']}` | {row['visual_type']} | {row['purpose']} | "
                f"`{row['query']}` | {row.get('x') or '—'} | {row.get('y') or '—'} | "
                f"{row.get('drill_action') or '—'} | {row.get('comparison_mode') or '—'} |"
            )
    lines += [
        "",
        "Machine-readable: `backend/config/kpi_semantic.json` → `metrics.*.visuals`.",
        "Page chrome (hero/status/related/narrative) remains in `page_modules`.",
        "",
    ]
    OUT_VIS.write_text("\n".join(lines), encoding="utf-8")


def write_drill(doc: dict) -> None:
    lines = [
        "# KPI drill registry",
        "",
        "Family drill paths. Levels are either governed dimensions or named entities (`transaction`, `case`, `network`, …).",
        "Source: `backend/semantic/drill.py`.",
        "",
        "## Family hierarchies",
        "",
        "| Family | Path |",
        "|--------|------|",
    ]
    for fam, path in doc["family_drill"].items():
        lines.append(f"| {fam} | {' → '.join(path)} |")
    lines += [
        "",
        "## Metric overrides",
        "",
        "| Metric | Path |",
        "|--------|------|",
    ]
    for mid, path in doc["metric_drill_overrides"].items():
        lines.append(f"| `{mid}` | {' → '.join(path)} |")
    lines += [
        "",
        "## Named entities",
        "",
        "| Entity | Source |",
        "|--------|--------|",
    ]
    for ent, spec in doc["entities"].items():
        lines.append(f"| `{ent}` | {spec.get('source') or spec.get('next_query')} |")
    lines += [
        "",
        "## Related metric graph",
        "",
        "Edge types: `driver_of`, `derived_from`, `correlates_with`, `parent_of`, `child_of`, `leading_indicator`, `lagging_indicator`.",
        "",
        "| From | Relation | To |",
        "|------|----------|----|",
    ]
    for edge in doc["relations"]:
        lines.append(f"| `{edge['from']}` | {edge['type']} | `{edge['to']}` |")
    lines += [
        "",
        "Query params on `/metrics/{id}`: `fy`, `geoLevel`, `geoKey`, `division`, `district`, `article`, `urbanRural`.",
        "Command Centre still uses `/api/executive/drill/{level}/{key}` for the inspector.",
        "",
    ]
    OUT_DRILL.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    doc = _pack()
    OUT_JSON.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_dimensions(doc)
    write_visuals(doc)
    write_drill(doc)
    print(f"wrote {OUT_JSON.relative_to(ROOT)}")
    print(f"wrote {OUT_DIM.relative_to(ROOT)}")
    print(f"wrote {OUT_VIS.relative_to(ROOT)}")
    print(f"wrote {OUT_DRILL.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
