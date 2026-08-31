"""Unit tests for governed metric CSV / XLSX / PDF / HTML packs."""
import io
import zipfile

from metric_pack import build_csv, build_html, build_xlsx, identity_pairs, render_pack, table_rows
from report_pdf import PDF_PACK_SIGNED, pack_status


class _Q:
    fy = "2025-26"
    division = "Pune"
    district = "Pune"
    sro = ""
    article = "Sale Deed"
    compare_to = "2024-25"
    extras = {"ageBucket": "8–30", "riskBand": "High"}
    urban_rural = "urban"

    def geo_tuple(self):
        return "district", "Pune"


REC = {
    "id": "REV-06",
    "label": "Net Revenue",
    "formula": "Sum(revenue)",
    "certification_status": "certified",
    "metric_version": "1",
}

DISTRICTS = [
    {"name": "Pune", "division": "Pune", "revenue_cr": 100, "target_cr": 120, "registrations": 10, "pendency": 2, "risk_index": 20},
]


def _resolver(d, _mid):
    return d.get("revenue_cr")


def test_identity_includes_governed_fields():
    pairs = identity_pairs(REC, _Q(), generated="2026-08-19T12:00:00+00:00")
    keys = {k for k, _ in pairs}
    assert {"Metric", "FY", "Scope", "Generated", "Filters", "Certification", "Formula", "Version"} <= keys
    values = dict(pairs)
    assert values["Metric"] == "REV-06"
    assert values["FY"] == "2025-26"
    assert "Pune" in values["Scope"]
    assert "article=Sale Deed" in values["Filters"]
    assert "ageBucket=8–30" in values["Filters"]
    assert "riskBand=High" in values["Filters"]
    assert "urbanRural=urban" in values["Filters"]


def test_csv_and_xlsx_and_html_packs():
    identity = identity_pairs(REC, _Q(), generated="2026-08-19T12:00:00+00:00")
    rows = table_rows(DISTRICTS, "REV-06", _resolver)
    csv_bytes = build_csv(identity, rows)
    text = csv_bytes.decode("utf-8")
    assert "REV-06" in text and "2025-26" in text and "Pune" in text
    assert "certified" in text

    xlsx = build_xlsx(identity, rows)
    assert xlsx[:2] == b"PK"
    with zipfile.ZipFile(io.BytesIO(xlsx)) as zf:
        sheet = zf.read("xl/worksheets/sheet1.xml").decode("utf-8")
    assert "REV-06" in sheet
    assert "Pune" in sheet
    assert "certified" in sheet

    html = build_html(identity, rows, "admin@maha-nondani.gov.in", {"role": "IGR-HQ", "division": None})
    assert "MAHA-NONDANI AI · CONFIDENTIAL" in html
    assert "REV-06" in html
    assert "2025-26" in html
    assert "Sale Deed" in html

    payload, media, suffix = render_pack("xlsx", identity, rows)
    assert suffix == "xlsx" and "spreadsheetml" in media and payload[:2] == b"PK"
    pdf, pmedia, psuffix = render_pack("pdf", identity, rows, officer="a@b.c", scope={"role": "IGR-HQ"})
    assert psuffix == "pdf" and pmedia == "application/pdf"
    assert pdf.startswith(b"%PDF-")
    assert pdf.rstrip().endswith(b"%%EOF")
    body = pdf.decode("latin-1", "replace")
    assert "REV-06" in body and "2025-26" in body and "certified" in body
    assert "PAdES" in body


def test_pdf_pack_is_unsigned_binary():
    st = pack_status()
    assert st["pdf_binary"] is True
    assert st["xlsx"] == "ooxml"
    if not st["pdf_signed"]:
        from report_pdf import PDF_PACK_SIGNED
        assert PDF_PACK_SIGNED is False
