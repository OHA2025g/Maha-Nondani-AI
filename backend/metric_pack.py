"""Governed metric export packs — CSV, XLSX, PDF binary, HTML letterhead.

No second React page. Identity, FY, scope, timestamp, filters, and certification
notes are always in the preamble. XLSX is OOXML (stdlib zipfile). PDF is a
native %PDF binary from the report service (unsigned — no PAdES cert).
Letterhead HTML remains for print via build_html.
"""
from __future__ import annotations

import csv
import io
import zipfile
from datetime import datetime, timezone
from html import escape as html_escape
from xml.sax.saxutils import escape as xml_escape

from analytics import _pct
from exports import _letterhead_html
from report_pdf import CT_PDF, build_pdf

CT_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
CT_CSV = "text/csv"
CT_HTML = "text/html"

COLUMNS = [
    "District",
    "Division",
    "Value",
    "Revenue_Cr",
    "Achievement_%",
    "Registrations",
    "Pendency",
    "Risk_Index",
]


def table_rows(districts: list, metric_id: str, resolver) -> list[list]:
    out = []
    for d in districts:
        out.append([
            d.get("name"),
            d.get("division"),
            resolver(d, metric_id),
            d.get("revenue_cr"),
            _pct(d.get("revenue_cr") or 0, d.get("target_cr") or 0),
            d.get("registrations"),
            d.get("pendency"),
            d.get("risk_index"),
        ])
    return out


def identity_pairs(rec: dict, query, generated: str | None = None) -> list[tuple[str, str]]:
    level, key = query.geo_tuple()
    ts = generated or datetime.now(timezone.utc).isoformat()
    extras = getattr(query, "extras", None) or {}
    urban = getattr(query, "urban_rural", None) or extras.get("urbanRural") or ""
    bits = [
        f"division={query.division or ''}",
        f"district={query.district or ''}",
        f"sro={query.sro or ''}",
        f"article={query.article or ''}",
        f"urbanRural={urban}",
        f"compare_to={query.compare_to or ''}",
    ]
    for extra_key in ("ageBucket", "riskBand", "channel", "defaceStatus", "zone", "journeyStage"):
        val = extras.get(extra_key)
        if val:
            bits.append(f"{extra_key}={val}")
    filters = "; ".join(bits)
    return [
        ("Title", "MAHA-NONDANI AI — Metric Intelligence Export"),
        ("Metric", rec["id"]),
        ("Label", rec.get("label") or ""),
        ("Formula", rec.get("formula") or ""),
        ("Certification", rec.get("certification_status") or ""),
        ("Version", str(rec.get("metric_version") or "")),
        ("FY", query.fy or ""),
        ("Scope", f"{level}/{key}"),
        ("Generated", ts),
        ("Filters", filters),
        ("Note", "Decision-support only. Not an official finding. Watermarked permissioned export."),
    ]


def build_csv(identity: list[tuple[str, str]], rows: list[list]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    for label, value in identity:
        w.writerow([label, value])
    w.writerow([])
    w.writerow(COLUMNS)
    for row in rows:
        w.writerow(row)
    return buf.getvalue().encode("utf-8")


def _xml_text(value) -> str:
    if value is None:
        s = ""
    else:
        s = str(value)
    s = "".join(ch for ch in s if ch in "\t\n" or ord(ch) >= 32)
    return xml_escape(s)


def _col_letter(idx: int) -> str:
    n = idx + 1
    letters = ""
    while n:
        n, rem = divmod(n - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def _xlsx_cell(row_i: int, col_i: int, value) -> str:
    ref = f"{_col_letter(col_i)}{row_i}"
    if isinstance(value, bool) or value is None:
        return f'<c r="{ref}" t="inlineStr"><is><t>{_xml_text(value if value is not None else "")}</t></is></c>'
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f'<c r="{ref}"><v>{value}</v></c>'
    return f'<c r="{ref}" t="inlineStr"><is><t>{_xml_text(value)}</t></is></c>'


def build_xlsx(identity: list[tuple[str, str]], rows: list[list]) -> bytes:
    sheet_rows = []
    r = 1
    for label, value in identity:
        cells = _xlsx_cell(r, 0, label) + _xlsx_cell(r, 1, value)
        sheet_rows.append(f'<row r="{r}">{cells}</row>')
        r += 1
    r += 1
    header_cells = "".join(_xlsx_cell(r, i, col) for i, col in enumerate(COLUMNS))
    sheet_rows.append(f'<row r="{r}">{header_cells}</row>')
    r += 1
    for row in rows:
        cells = "".join(_xlsx_cell(r, i, cell) for i, cell in enumerate(row))
        sheet_rows.append(f'<row r="{r}">{cells}</row>')
        r += 1
    sheet = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(sheet_rows)}</sheetData></worksheet>'
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Export" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/></Relationships>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/></Relationships>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("xl/workbook.xml", workbook)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/worksheets/sheet1.xml", sheet)
    return buf.getvalue()


def build_html(identity: list[tuple[str, str]], rows: list[list], officer: str, scope: dict) -> str:
    meta_rows = "".join(
        f"<tr><th>{html_escape(str(k))}</th><td>{html_escape(str(v))}</td></tr>"
        for k, v in identity
    )
    body_rows = "".join(
        "<tr>" + "".join(f"<td>{html_escape('' if c is None else str(c))}</td>" for c in row) + "</tr>"
        for row in rows
    )
    heads = "".join(f"<th>{html_escape(c)}</th>" for c in COLUMNS)
    body = (
        f"<table><thead><tr><th>Field</th><th>Value</th></tr></thead><tbody>{meta_rows}</tbody></table>"
        f"<table><thead><tr>{heads}</tr></thead><tbody>{body_rows}</tbody></table>"
    )
    title = next((v for k, v in identity if k == "Label"), "Metric export")
    metric_id = next((v for k, v in identity if k == "Metric"), "")
    return _letterhead_html(f"Metric pack — {metric_id} {title}", body, officer, scope)


def render_pack(
    fmt: str,
    identity: list[tuple[str, str]],
    rows: list[list],
    *,
    officer: str = "",
    scope: dict | None = None,
    chart_sections: list[dict] | None = None,
) -> tuple[bytes, str, str]:
    """Return (payload, media_type, filename_suffix)."""
    if fmt == "xlsx":
        return build_xlsx(identity, rows), CT_XLSX, "xlsx"
    if fmt == "pdf":
        return build_pdf(identity, rows, COLUMNS, chart_sections=chart_sections), CT_PDF, "pdf"
    if fmt == "html":
        html = build_html(identity, rows, officer, scope or {})
        return html.encode("utf-8"), CT_HTML, "html"
    return build_csv(identity, rows), CT_CSV, "csv"
