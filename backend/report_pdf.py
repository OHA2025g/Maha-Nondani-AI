"""Report-service PDF binary (stdlib). PAdES-B-B CMS when a cert is provisioned.

XLSX remains OOXML via zipfile. Letterhead HTML stays available for print
(build_html). export.pdf returns application/pdf starting with %PDF.
"""
from __future__ import annotations

from pdf_pades import sign_pdf_bytes, signing_provisioned

CT_PDF = "application/pdf"


def pack_status() -> dict:
    signed = signing_provisioned()
    return {
        "xlsx": "ooxml",
        "pdf_binary": True,
        "pdf_signed": signed,
        "pades": "B-B" if signed else None,
        "note": (
            "Metric and executive /export.pdf are native PDF from the report service. "
            + ("PAdES-B-B CMS attached via provisioned cert." if signed else
               "PAdES/PKI signing waits for PDF_SIGNING_CERT_PEM + PDF_SIGNING_KEY_PEM (or *_PATH).")
        ),
    }


PDF_PACK_SIGNED = signing_provisioned()


def _pdf_escape(text: str) -> str:
    raw = (text or "").encode("latin-1", "replace").decode("latin-1")
    return raw.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap(text: str, width: int = 96) -> list[str]:
    s = text or ""
    if len(s) <= width:
        return [s]
    out = []
    while s:
        out.append(s[:width])
        s = s[width:]
    return out


def _page_stream(lines: list[str]) -> bytes:
    chunks = ["BT", "/F1 9 Tf", "50 800 Td", "12 TL"]
    for i, line in enumerate(lines):
        if i:
            chunks.append("T*")
        chunks.append(f"({_pdf_escape(line)}) Tj")
    chunks.append("ET")
    return "\n".join(chunks).encode("latin-1", "replace")


def build_pdf_bytes(lines: list[str], *, title: str = "Metric pack") -> bytes:
    wrapped: list[str] = []
    for line in lines:
        wrapped.extend(_wrap(line))
    per_page = 58
    if not wrapped:
        wrapped = ["(empty pack)"]
    pages = [wrapped[i:i + per_page] for i in range(0, len(wrapped), per_page)]
    streams = [_page_stream(p) for p in pages]
    n = len(streams)
    font_id = 3 + n
    info_id = font_id + 1 + n

    objs: dict[int, bytes] = {}
    kids = " ".join(f"{3 + i} 0 R" for i in range(n))
    objs[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objs[2] = f"<< /Type /Pages /Kids [{kids}] /Count {n} >>".encode("ascii")
    objs[font_id] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    for i, stream in enumerate(streams):
        page_id = 3 + i
        content_id = font_id + 1 + i
        objs[page_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Contents {content_id} 0 R "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> >>"
        ).encode("ascii")
        objs[content_id] = (
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream"
        )
    producer = "MAHA-NONDANI AI report service"
    signed_note = "false (PKI not provisioned)"
    objs[info_id] = (
        f"<< /Title ({_pdf_escape(title)}) /Producer ({_pdf_escape(producer)}) "
        f"/Subject ({_pdf_escape(signed_note)}) >>"
    ).encode("latin-1", "replace")

    order = [1, 2] + list(range(3, 3 + n)) + [font_id] + list(range(font_id + 1, font_id + 1 + n)) + [info_id]
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = {0: 0}
    for oid in order:
        offsets[oid] = len(out)
        out.extend(f"{oid} 0 obj\n".encode("ascii"))
        out.extend(objs[oid])
        out.extend(b"\nendobj\n")
    xref_pos = len(out)
    size = info_id + 1
    out.extend(f"xref\n0 {size}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for oid in range(1, size):
        out.extend(f"{offsets[oid]:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer << /Size {size} /Root 1 0 R /Info {info_id} 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def build_pdf(
    identity: list[tuple[str, str]],
    rows: list[list],
    columns: list[str],
    *,
    chart_sections: list[dict] | None = None,
) -> bytes:
    lines = ["MAHA-NONDANI AI - Governed export (decision-support only)"]
    lines.append("PDF binary from report service. Not a PAdES-signed instrument.")
    for key, value in identity:
        lines.append(f"{key}: {value}")
    lines.append("")
    lines.append(" | ".join(columns))
    for row in rows:
        lines.append(" | ".join("" if c is None else str(c) for c in row))
    for section in chart_sections or []:
        title = section.get("title") or "Chart"
        cols = section.get("columns") or []
        sec_rows = section.get("rows") or []
        lines.append("")
        lines.append(f"Chart table mode — {title} (serialized table, not a screenshot)")
        if cols:
            lines.append(" | ".join(cols))
        for row in sec_rows:
            lines.append(" | ".join("" if c is None else str(c) for c in row))
    title = next((v for k, v in identity if k == "Metric"), "Metric pack")
    raw = build_pdf_bytes(lines, title=str(title))
    signed, ok = sign_pdf_bytes(raw)
    return signed if ok else raw
