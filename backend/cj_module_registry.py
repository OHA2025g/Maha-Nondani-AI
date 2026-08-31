"""Citizen Journey module dashboard registry — M1–M15."""
from __future__ import annotations

from cj_metric_registry import CJ_MODULES, list_cj_metrics

# Featured KPIs per module (curated strip; full list from registry module filter).
CJ_MODULE_FEATURED: dict[str, list[str]] = {
    "M1": ["CJ-KPI-057", "CJ-KPI-002", "CJ-KPI-003", "CJ-KPI-006", "CJ-KPI-007", "CJ-KPI-008", "CJ-KPI-009", "CJ-KPI-047"],
    "M2": ["CJ-KPI-001", "CJ-KPI-002", "CJ-KPI-003", "CJ-KPI-004", "CJ-KPI-005"],
    "M3": ["CJ-KPI-055", "CJ-KPI-012", "CJ-KPI-013", "CJ-KPI-003"],
    "M4": ["CJ-KPI-008", "CJ-KPI-015", "CJ-KPI-016", "CJ-KPI-018", "CJ-KPI-019", "CJ-KPI-021", "CJ-KPI-022"],
    "M5": ["CJ-KPI-023", "CJ-KPI-024", "CJ-KPI-025", "CJ-KPI-027"],
    "M6": ["CJ-KPI-028", "CJ-KPI-030", "CJ-KPI-031", "CJ-KPI-032", "CJ-KPI-033", "CJ-KPI-010"],
    "M7": ["CJ-KPI-037", "CJ-KPI-038", "CJ-KPI-040", "CJ-KPI-041", "CJ-KPI-011"],
    "M8": ["CJ-KPI-042", "CJ-KPI-044", "CJ-KPI-045", "CJ-KPI-046"],
    "M9": ["CJ-KPI-047", "CJ-KPI-048", "CJ-KPI-009"],
    "M10": ["CJ-KPI-049", "CJ-KPI-050"],
    "M11": ["CJ-KPI-001", "CJ-KPI-002", "CJ-KPI-006", "CJ-KPI-007"],
    "M12": ["CJ-KPI-051", "CJ-KPI-052", "CJ-KPI-053", "CJ-KPI-054"],
    "M13": ["CJ-KPI-056"],
    "M14": ["CJ-KPI-058", "CJ-KPI-059", "CJ-KPI-060", "CJ-KPI-061", "CJ-KPI-062"],
    "M15": [],  # governance — links to full registry
}

CJ_MODULE_PANELS: dict[str, list[str]] = {
    "M1": ["kpi_strip", "funnel", "district_map", "alerts"],
    "M2": ["kpi_strip", "funnel", "stage_conversions", "sankey"],
    "M3": ["kpi_strip", "friction_heatmap"],
    "M4": ["kpi_strip", "search_breakdown", "forms_breakdown"],
    "M5": ["kpi_strip", "payment_breakdown"],
    "M6": ["kpi_strip", "appointment_breakdown"],
    "M7": ["kpi_strip", "call_drivers"],
    "M8": ["kpi_strip", "grievance_trend"],
    "M9": ["kpi_strip", "csat_trend"],
    "M10": ["kpi_strip", "language_share"],
    "M11": ["kpi_strip", "cohorts", "sample_paths"],
    "M12": ["kpi_strip", "error_breakdown"],
    "M13": ["kpi_strip", "experiments"],
    "M14": ["kpi_strip", "dq_summary"],
    "M15": ["registry"],
}

CJ_MODULE_ROUTES = {mid: f"/citizen-journey/module/{mid}" for mid in CJ_MODULES}

CJ_EXPERIENCE_ROUTES = {
    "M1": "/citizen",
    "M2": "/citizen-journey/module/M2",
    "M3": "/citizen-journey/module/M3",
    "M4": "/citizen-journey/digital",
    "M5": "/citizen-journey/payment",
    "M6": "/citizen-journey/appointment",
    "M7": "/citizen-journey/support",
    "M8": "/citizen-journey/grievance",
    "M9": "/citizen-journey/satisfaction",
    "M10": "/citizen-journey/language",
    "M11": "/citizen-journey/mining",
    "M12": "/citizen-journey/incidents",
    "M13": "/citizen-journey/improvement",
    "M14": "/citizen-journey/data-quality",
    "M15": "/citizen-journey/governance",
}


def is_cj_module(module_id: str) -> bool:
    return module_id in CJ_MODULES


def get_cj_module(module_id: str) -> dict:
    if module_id not in CJ_MODULES:
        raise KeyError(module_id)
    kpis = list_cj_metrics(module=module_id)
    featured = CJ_MODULE_FEATURED.get(module_id) or [k["id"] for k in kpis[:8]]
    return {
        "id": module_id,
        "name": CJ_MODULES[module_id],
        "route": CJ_EXPERIENCE_ROUTES.get(module_id, CJ_MODULE_ROUTES[module_id]),
        "experience_route": CJ_EXPERIENCE_ROUTES.get(module_id),
        "description": f"Governed analytics for {CJ_MODULES[module_id]}.",
        "featured_kpis": featured,
        "kpi_count": len(kpis),
        "panels": CJ_MODULE_PANELS.get(module_id, ["kpi_strip"]),
        "kpis": kpis,
    }


def list_cj_modules() -> list[dict]:
    rows = []
    for mid in sorted(CJ_MODULES):
        mod = get_cj_module(mid)
        rows.append({
            "id": mod["id"],
            "name": mod["name"],
            "route": mod["route"],
            "experience_route": mod.get("experience_route"),
            "kpi_count": mod["kpi_count"],
            "featured_kpis": mod["featured_kpis"],
            "panels": mod["panels"],
        })
    return rows
