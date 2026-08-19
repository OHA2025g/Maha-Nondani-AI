"""Export / report service — CSV and letterhead HTML packs with watermark."""
from __future__ import annotations

import csv
import io
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse, HTMLResponse, PlainTextResponse
from db import db
from auth import get_current_user
from rbac import require_perm, effective_scope, filter_districts, parse_perspective, hq_query_preview_scope
from audit import log_event
from report_pdf import CT_PDF, build_pdf_bytes

exports_router = APIRouter(prefix="/api/export", tags=["export"])


def _pct(a, b):
    return round(a / b * 100, 1) if b else 0.0


def _letterhead_html(title: str, body_rows: str, officer: str, scope: dict) -> str:
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/><title>{title}</title>
<style>
@page {{ margin: 18mm; }}
body {{ font-family: Georgia, serif; color: #111; }}
.header {{ border-bottom: 3px double #1B4F9C; padding-bottom: 12px; margin-bottom: 16px; }}
.seal {{ display:inline-block; width:48px; height:48px; border:2px solid #B8860B; border-radius:50%;
  text-align:center; line-height:48px; font-size:11px; color:#1B4F9C; font-weight:bold; }}
h1 {{ font-size: 18px; margin: 8px 0 4px; color:#1B4F9C; }}
.meta {{ font-size: 11px; color:#444; }}
table {{ width:100%; border-collapse: collapse; font-size: 12px; margin-top: 12px; }}
th, td {{ border: 1px solid #ccc; padding: 6px 8px; text-align: left; }}
th {{ background: #eef3fb; }}
.wm {{ position: fixed; bottom: 12px; right: 18px; opacity: 0.35; font-size: 11px; color:#1B4F9C;
  transform: rotate(-12deg); pointer-events:none; }}
.footer {{ margin-top: 24px; font-size: 10px; color:#666; border-top: 1px solid #ddd; padding-top: 8px; }}
@media print {{ .no-print {{ display:none; }} }}
</style></head><body>
<div class="wm">MAHA-NONDANI AI · CONFIDENTIAL · GOVERNED EXPORT</div>
<div class="header">
  <span class="seal">IGR</span>
  <h1>Government of Maharashtra — Inspector General of Registration</h1>
  <div class="meta">{title}</div>
  <div class="meta">Officer: {officer} · Scope: {scope.get('role')} / {scope.get('division') or 'Statewide'} · {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}</div>
</div>
{body_rows}
<div class="footer">Decision-support only. Not an official finding. Watermarked permissioned export · MAHA-NONDANI AI</div>
</body></html>"""


@exports_router.get("/executive.csv")
async def export_executive_csv(
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
    division: str | None = Query(None),
    district: str | None = Query(None),
    office: str | None = Query(None),
):
    require_perm(user, "executive", "export")
    scope = hq_query_preview_scope(user, division, district, office) or effective_scope(user, perspective)
    districts = filter_districts(await db.districts.find({}, {"_id": 0}).to_list(200), scope)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["MAHA-NONDANI AI — Executive Export"])
    w.writerow(["Generated", datetime.now(timezone.utc).isoformat()])
    w.writerow(["Scope role", scope.get("role"), "Division", scope.get("division") or "Statewide"])
    w.writerow([])
    w.writerow(["District", "Division", "Revenue_Cr", "Target_Cr", "Achievement_%", "Registrations", "SLA_%", "Risk_Index", "Pendency"])
    for d in districts:
        w.writerow([
            d["name"], d["division"], d["revenue_cr"], d["target_cr"],
            _pct(d["revenue_cr"], d["target_cr"]), d["registrations"],
            d["sla_compliance"], d["risk_index"], d["pendency"],
        ])
    await log_event(actor=user, action="export", resource="executive", meta={"format": "csv", "rows": len(districts)})
    data = buf.getvalue().encode("utf-8")
    return StreamingResponse(
        io.BytesIO(data),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=executive_export.csv"},
    )


@exports_router.get("/executive.pdf")
async def export_executive_pdf(
    user=Depends(get_current_user),
    perspective: str | None = Depends(parse_perspective),
    division: str | None = Query(None),
    district: str | None = Query(None),
    office: str | None = Query(None),
):
    require_perm(user, "executive", "export")
    scope = hq_query_preview_scope(user, division, district, office) or effective_scope(user, perspective)
    districts = filter_districts(await db.districts.find({}, {"_id": 0}).to_list(200), scope)
    rev = sum(d["revenue_cr"] for d in districts) if districts else 0
    tgt = sum(d["target_cr"] for d in districts) if districts else 0
    if scope.get("role") == "SRO" and scope.get("office"):
        grain = scope["office"]
        title = f"{grain} SRO Command Centre Brief"
    elif scope.get("role") == "JDR" and scope.get("district"):
        grain = scope["district"]
        title = f"{grain} District Command Centre Brief"
    elif scope.get("role") == "DIG":
        grain = scope.get("division") or "Statewide"
        title = f"{grain} Division Command Centre Brief"
    else:
        grain = scope.get("division") or "Statewide"
        title = "Executive Command Centre Brief"
    lines = [
        f"MAHA-NONDANI AI - {title}",
        "PDF binary from report service. Not a PAdES-signed instrument.",
        f"Officer: {user.get('email') or ''}",
        f"Scope: {scope.get('role')} / {grain}",
        f"Net Revenue (YTD) Cr: {round(rev, 0)}",
        f"Target Cr: {round(tgt, 0)}",
        f"Achievement %: {_pct(rev, tgt)}",
        "",
        "District | Revenue Cr | Achievement %",
    ]
    for d in sorted(districts, key=lambda x: -x["revenue_cr"])[:15]:
        lines.append(f"{d['name']} | {d['revenue_cr']} | {_pct(d['revenue_cr'], d['target_cr'])}")
    await log_event(actor=user, action="export", resource="executive", meta={"format": "pdf"})
    data = build_pdf_bytes(lines, title=title)
    return StreamingResponse(
        io.BytesIO(data),
        media_type=CT_PDF,
        headers={"Content-Disposition": "attachment; filename=executive_brief.pdf"},
    )


@exports_router.get("/table.csv")
async def export_generic_table(
    module: str = "executive",
    user=Depends(get_current_user),
):
    require_perm(user, module if module in ("executive", "risk", "fraud", "office", "refund", "asr", "citizen", "forecast") else "executive", "export")
    collection_map = {
        "risk": "risk_cases",
        "refund": "refund_cases",
        "asr": "asr_zones",
        "office": "sros",
        "fraud": "fraud_networks",
    }
    coll = collection_map.get(module, "districts")
    rows = await db[coll].find({}, {"_id": 0}).to_list(1000)
    if not rows:
        return PlainTextResponse("No data\n", media_type="text/csv")
    keys = sorted({k for r in rows for k in r.keys() if not isinstance(r[k], (list, dict))})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=keys, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k) for k in keys})
    await log_event(actor=user, action="export", resource=module, meta={"format": "csv", "rows": len(rows)})
    return StreamingResponse(
        io.BytesIO(buf.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={module}_export.csv"},
    )


@exports_router.get("/office/scorecard.html")
async def office_scorecard(user=Depends(get_current_user), perspective: str | None = Depends(parse_perspective)):
    require_perm(user, "office", "export")
    from rbac import filter_sros
    scope = effective_scope(user, perspective)
    sros = filter_sros(await db.sros.find({}, {"_id": 0}).to_list(500), scope)
    rows = "".join(
        f"<tr><td>{s.get('code')}</td><td>{s.get('name')}</td><td>{s.get('utilisation')}</td><td>{s.get('wait_p50')}</td></tr>"
        for s in sros[:40]
    )
    body = f"<table><thead><tr><th>Code</th><th>Name</th><th>Util%</th><th>Wait P50</th></tr></thead><tbody>{rows}</tbody></table>"
    html = _letterhead_html("Office Scorecard Pack", body, user.get("email") or "", scope)
    await log_event(actor=user, action="export", resource="office", meta={"format": "scorecard"})
    return HTMLResponse(html)
