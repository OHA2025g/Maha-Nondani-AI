#!/usr/bin/env python3
"""Phase 1 inventory — parse frontend KpiCards + workspace/MIS catalogs. Does not change metric IDs."""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONT = ROOT / "frontend" / "src"
OUT = ROOT / "docs" / "kpi-intelligence" / "dashboard_metric_inventory.json"

KPI_RE = re.compile(r"<KpiCard\b[\s\S]*?/>", re.MULTILINE)
HREF_ID = re.compile(r'metricHref\("([^"]+)"')
LABEL = re.compile(r'label="([^"]+)"')
TESTID = re.compile(r'testid="([^"]+)"')
VALUE_KEY = re.compile(r"\bk\.([a-zA-Z0-9_]+)")


PAGE_META = {
    "Forecast.js": {
        "page": "Revenue Forecasting",
        "route": "/forecast",
        "api": "/api/forecast/overview",
        "component": "Forecast",
        "filter_context": ["RBAC role scope"],
        "drill_behavior": "href to /metrics/{id}; DrillInspector not on this path",
    },
    "Risk.js": {
        "page": "Undervaluation & Leakage Risk",
        "route": "/risk",
        "api": "/api/risk/overview",
        "component": "Risk",
        "filter_context": ["RBAC district scope"],
        "drill_behavior": "href to /metrics/{id}",
    },
    "Fraud.js": {
        "page": "Fraud & Collusion Networks",
        "route": "/fraud",
        "api": "/api/fraud/overview",
        "component": "Fraud",
        "filter_context": ["RBAC district scope"],
        "drill_behavior": "href to /metrics/{id}",
    },
    "Office.js": {
        "page": "Office Performance & Capacity",
        "route": "/office",
        "api": "/api/office/overview",
        "component": "Office",
        "filter_context": ["RBAC district/SRO scope"],
        "drill_behavior": "href to /metrics/{id}",
    },
    "Refund.js": {
        "page": "Refund & Adjudication",
        "route": "/refund",
        "api": "/api/refund/overview",
        "component": "Refund",
        "filter_context": ["RBAC district scope"],
        "drill_behavior": "href to /metrics/{id}",
    },
    "Citizen.js": {
        "page": "Citizen Journey & Experience",
        "route": "/citizen",
        "api": "/api/citizen/overview",
        "component": "Citizen",
        "filter_context": ["RBAC district scope"],
        "drill_behavior": "href to /metrics/{id}",
    },
    "Asr.js": {
        "page": "Property Market & ASR",
        "route": "/asr",
        "api": "/api/asr/overview",
        "component": "Asr",
        "filter_context": ["RBAC district scope"],
        "drill_behavior": "href to /metrics/{id}",
    },
}

EXECUTIVE_CARDS = [
    ("kpi-revenue", "Net Revenue (YTD)", "REV-06", "net_revenue_cr"),
    ("kpi-achievement", "Target Achievement", "REV-08", "achievement"),
    ("kpi-registrations", "Registrations", "REG-01", "registrations"),
    ("kpi-online", "Online Share", "SRV-10", "online_share"),
    ("kpi-sla", "SLA Compliance", "SRV-03", "sla_compliance"),
    ("kpi-pendency", "Pendency", "PEN-01", "pendency"),
    ("kpi-risk", "Risk Index", "RSK-03", "risk_index"),
    ("kpi-availability", "System Availability", "SYS-01", "availability"),
]


def parse_file(path: Path) -> list[dict]:
    text = path.read_text()
    meta = PAGE_META[path.name]
    cards = []
    for m in KPI_RE.finditer(text):
        block = m.group(0)
        hid = HREF_ID.search(block)
        lab = LABEL.search(block)
        tid = TESTID.search(block)
        vk = VALUE_KEY.search(block)
        cards.append({
            "page": meta["page"],
            "route": meta["route"],
            "component": "KpiCard",
            "host_component": meta["component"],
            "display_title": lab.group(1) if lab else None,
            "testid": tid.group(1) if tid else None,
            "metric_id": hid.group(1) if hid else None,
            "api_data_source": meta["api"],
            "value_field": vk.group(1) if vk else None,
            "click_behavior": meta["drill_behavior"],
            "visual": "KpiCard (value + optional trend)",
            "filter_context": meta["filter_context"],
            "drill_behavior": meta["drill_behavior"],
            "source_file": str(path.relative_to(ROOT)),
        })
    return cards


def _ast_str_list(node) -> list[str]:
    if isinstance(node, ast.List):
        out = []
        for elt in node.elts:
            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                out.append(elt.value)
            elif isinstance(elt, ast.JoinedStr):
                # f"REV-{i:02d}" comprehensions are handled separately
                pass
        return out
    return []


def workspace_cards() -> list[dict]:
    """Parse certify.WORKSPACES without importing Motor/db."""
    src = (ROOT / "backend" / "certify.py").read_text()
    tree = ast.parse(src)
    cards = []
    for node in tree.body:
        if not (isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "WORKSPACES" for t in node.targets
        )):
            continue
        if not isinstance(node.value, ast.List):
            continue
        for ws in node.value.elts:
            if not isinstance(ws, ast.Dict):
                continue
            fields = {}
            for k, v in zip(ws.keys, ws.values):
                if isinstance(k, ast.Constant):
                    fields[k.value] = v
            ws_id = fields["id"].value if isinstance(fields.get("id"), ast.Constant) else None
            name = fields["name"].value if isinstance(fields.get("name"), ast.Constant) else None
            key = fields["key"].value if isinstance(fields.get("key"), ast.Constant) else None
            kpis_node = fields.get("kpis")
            kpis: list[str] = []
            if isinstance(kpis_node, ast.List):
                kpis = _ast_str_list(kpis_node)
            elif isinstance(kpis_node, ast.ListComp):
                # [f"REV-{i:02d}" for i in range(1, 14)]
                elt = kpis_node.elt
                gen = kpis_node.generators[0]
                lo, hi = None, None
                if isinstance(gen.iter, ast.Call) and isinstance(gen.iter.func, ast.Name) and gen.iter.func.id == "range":
                    args = gen.iter.args
                    if len(args) == 2 and all(isinstance(a, ast.Constant) for a in args):
                        lo, hi = args[0].value, args[1].value
                prefix = None
                if isinstance(elt, ast.JoinedStr):
                    for part in elt.values:
                        if isinstance(part, ast.Constant) and isinstance(part.value, str):
                            prefix = part.value.rstrip("-")
                            break
                if prefix and lo is not None:
                    kpis = [f"{prefix}-{i:02d}" for i in range(lo, hi)]
            for kid in kpis:
                cards.append({
                    "page": f"Executive workspace: {name}",
                    "route": f"/executive/workspaces/{ws_id}",
                    "component": "KpiCard",
                    "host_component": "ExecutiveWorkspaces",
                    "display_title": kid,
                    "testid": f"ws-kpi-{kid}",
                    "metric_id": kid,
                    "api_data_source": f"/api/certify/workspaces/{ws_id}",
                    "value_field": "tiles[].value",
                    "click_behavior": "onExplain sets DrillContext.metricId; href navigates to /metrics/{id}",
                    "visual": "KpiCard grid",
                    "filter_context": ["workspaceId", "drill.fy", "RBAC scope"],
                    "drill_behavior": "DrillInspector on /executive/* plus metric page",
                    "source_file": "backend/certify.py + frontend/src/pages/ExecutiveWorkspaces.js",
                    "workspace_key": key,
                })
    return cards


def mis_cards() -> list[dict]:
    src = (ROOT / "backend" / "mis.py").read_text()
    tree = ast.parse(src)
    cards = []
    for node in tree.body:
        if not (isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "KPI_ITEMS" for t in node.targets
        )):
            continue
        if not isinstance(node.value, ast.List):
            continue
        for item in node.value.elts:
            if not isinstance(item, ast.Dict):
                continue
            rec = {}
            for k, v in zip(item.keys, item.values):
                if isinstance(k, ast.Constant) and isinstance(v, ast.Constant):
                    rec[k.value] = v.value
            mid = rec.get("id")
            if not mid:
                continue
            cards.append({
                "page": "KPI Register (MIS)",
                "route": "/?tab=mis",
                "component": "MisRegister table button",
                "host_component": "MisRegister",
                "display_title": rec.get("kpi"),
                "testid": f"mis-kpi-{mid}",
                "metric_id": mid,
                "api_data_source": "/api/executive/mis",
                "value_field": "item.value",
                "click_behavior": "sets drill.metricId; Open link to /metrics/{id}",
                "visual": "table value (not KpiCard)",
                "filter_context": ["MisFilters", "drill.fy/district"],
                "drill_behavior": "inspector on executive path + metric page link",
                "source_file": "backend/mis.py + frontend/src/pages/MisRegister.js",
                "workspace_id": rec.get("workspace_id"),
                "section": rec.get("section"),
            })
    return cards


def main():
    cards = []
    pages = FRONT / "pages"
    for name in ["Forecast.js", "Risk.js", "Fraud.js", "Office.js", "Refund.js", "Citizen.js", "Asr.js"]:
        cards.extend(parse_file(pages / name))
    for tid, title, mid, field in EXECUTIVE_CARDS:
        cards.append({
            "page": "Executive Command Centre",
            "route": "/",
            "component": "KpiCard",
            "host_component": "Executive",
            "display_title": title,
            "testid": tid,
            "metric_id": mid,
            "api_data_source": "/api/executive/overview",
            "value_field": field,
            "click_behavior": "onExplain sets DrillContext.metricId; href navigates to /metrics/{id}",
            "visual": "KpiCard (value + trend)",
            "filter_context": ["fy", "drill.geoLevel", "drill.slices"],
            "drill_behavior": "Command Centre DrillInspector + metric page",
            "source_file": "frontend/src/pages/Executive.js",
        })
    cards.extend(workspace_cards())
    cards.extend(mis_cards())
    cards.append({
        "page": "Public Transparency",
        "route": "/public",
        "component": "custom panel (not KpiCard)",
        "host_component": "PublicPortal",
        "display_title": "Statewide CSAT",
        "testid": None,
        "metric_id": None,
        "nearest_metric_id": "CIT-03",
        "api_data_source": "/api/mods/citizen/public-satisfaction",
        "value_field": "statewide_csat",
        "click_behavior": "none",
        "visual": "static number panel",
        "filter_context": [],
        "drill_behavior": "none",
        "source_file": "frontend/src/pages/PublicPortal.js",
        "note": "Not wired to metric intelligence; nearest catalog ID is CIT-03.",
    })

    metric_definition_files = [
        {"path": "backend/metrics.py", "role": "PDF dictionary METRIC_CATALOG (~115 IDs), stamp_kpis, metric_meta"},
        {"path": "backend/metric_registry.py", "role": "Alias overlay + EXTRA_CATALOG (PEAK-01, SRO-REV, SRO-GROWTH, SRO-LOW)"},
        {"path": "backend/mis.py", "role": "KPI_ITEMS (32 screenshot KPIs); some IDs collide in meaning with catalog"},
        {"path": "backend/certify.py", "role": "compute_kpi_snapshot formulas + WORKSPACES tile ID lists"},
        {"path": "backend/analytics.py", "role": "KPI_CODES + per-module overview KPI dicts (field names, not catalog IDs)"},
        {"path": "backend/ingest.py", "role": "Exposes METRIC_CATALOG for ingestion mapping"},
        {"path": "backend/metric_intel.py", "role": "Generic /api/metrics/* composers over snapshot + marts"},
        {"path": "frontend/src/lib/drillLinks.js", "role": "OVERVIEW_KPI_METRICS / SYSTEM_TO_METRIC / ACTION_METRIC"},
        {"path": "frontend/src/lib/metricLinks.js", "role": "DASHBOARD_KPI_IDS field→ID maps for domain pages"},
        {"path": "memory/PDF_ACCEPTANCE.md", "role": "Product acceptance language for catalog KPIs"},
        {"path": "memory/PRD.md", "role": "Product KPI language"},
        {"path": "memory/ROADMAP_500.md", "role": "Roadmap KPI language"},
    ]

    unique_ids = sorted({c["metric_id"] for c in cards if c.get("metric_id")})
    doc = {
        "generated_by": "backend/scripts/build_dashboard_metric_inventory.py",
        "phase": 1,
        "card_count": len(cards),
        "unique_metric_ids_on_dashboards": unique_ids,
        "unique_metric_id_count": len(unique_ids),
        "metric_definition_files": metric_definition_files,
        "cards": cards,
        "notes": [
            "Several dashboard fields share one canonical ID (nearest-governed mapping; Phase 2).",
            "Workspace display titles currently equal metric IDs until the UI looks up catalog labels.",
            "Phase 1 does not rename or merge IDs.",
            "Public CSAT is not a KpiCard and is not linked to /metrics.",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=2) + "\n")
    print("wrote", OUT, "cards", len(cards), "unique_ids", len(unique_ids))


if __name__ == "__main__":
    main()
