"""Dashboard KPI clickability audit — every KpiCard must link to /metrics/:id or be documented."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONT = ROOT / "frontend" / "src"
OUT = ROOT / "docs" / "kpi-intelligence" / "CLICKABILITY_AUDIT.md"

KPI_RE = re.compile(r"<KpiCard\b[\s\S]*?(?:/>|>[\s\S]*?</KpiCard>)", re.MULTILINE)
HREF = re.compile(r"href=\{")
METRIC_HREF = re.compile(r"metricHref\(")
TESTID = re.compile(r'testid="([^"]+)"')
LABEL = re.compile(r'label="([^"]+)"')
METRIC_ID = re.compile(r'metricHref\("([^"]+)"')

# Not KpiCard — documented non-clickable or alternate navigation.
DOCUMENTED_NON_KPICARD = [
    ("PublicPortal statewide CSAT panel", "/public", "Statewide annotation only — not linked to a catalog metric (P8 #95)."),
    ("Run-rate strip on Executive", "/", "Derived pace/projection, not a catalog KPI card."),
    ("Executive workspace + MIS tiles", "/executive/workspaces/:id and /?tab=mis", "Not static KpiCard string IDs; href={metricHref(t.id)} / Open link. See WORKSPACE_TILE_AUDIT.md. Collision IDs keep catalog IDs."),
]


def scan() -> list[dict]:
    rows = []
    for path in sorted((FRONT / "pages").glob("*.js")):
        text = path.read_text()
        for m in KPI_RE.finditer(text):
            block = m.group(0)
            clickable = bool(HREF.search(block) or METRIC_HREF.search(block))
            mid = METRIC_ID.search(block)
            rows.append({
                "file": str(path.relative_to(ROOT)),
                "testid": (TESTID.search(block) or type("x", (), {"group": lambda *_: None})()).group(1) if TESTID.search(block) else None,
                "label": (LABEL.search(block).group(1) if LABEL.search(block) else None),
                "metric_id": mid.group(1) if mid else ("workspace-id" if clickable else None),
                "clickable": clickable,
            })
    return rows


def render(rows: list[dict]) -> str:
    missing = [r for r in rows if not r["clickable"]]
    lines = [
        "# KPI clickability audit",
        "",
        f"Scanned `{len(rows)}` `<KpiCard>` instances under `frontend/src/pages`.",
        "",
        f"**Clickable:** {len(rows) - len(missing)} · **Missing href:** {len(missing)}",
        "",
        "Governed cards must open `/metrics/:metricId` via `href={metricHref(...)}`.",
        "Semantic-gap nearest-IDs (e.g. screened → RSK-01) remain clickable; the gap is documented in KPI_CROSSWALK.md.",
        "",
        "## Documented non-KpiCard surfaces",
        "",
        "| Surface | Route | Reason |",
        "|---------|-------|--------|",
    ]
    for name, route, reason in DOCUMENTED_NON_KPICARD:
        lines.append(f"| {name} | `{route}` | {reason} |")
    lines += ["", "## Cards", "", "| File | testid | Label | Metric | Clickable |", "|------|--------|-------|--------|-----------|"]
    for r in rows:
        lines.append(
            f"| `{r['file']}` | {r['testid'] or '—'} | {r['label'] or '—'} | {r['metric_id'] or '—'} | {'yes' if r['clickable'] else 'NO'} |"
        )
    if missing:
        lines += ["", "## Failures", ""]
        for r in missing:
            lines.append(f"- `{r['file']}` {r['testid']} has no href")
    else:
        lines += ["", "All scanned KpiCards are clickable.", ""]
    return "\n".join(lines) + "\n"


def main() -> int:
    rows = scan()
    OUT.write_text(render(rows))
    print("wrote", OUT, "cards", len(rows), "missing", sum(1 for r in rows if not r["clickable"]))
    return 0 if all(r["clickable"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
