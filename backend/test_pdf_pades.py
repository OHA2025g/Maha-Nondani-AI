from pdf_pades import generate_ephemeral_test_pems, sign_pdf_bytes
from report_pdf import build_pdf_bytes, pack_status


def test_unsigned_without_cert(monkeypatch):
    monkeypatch.delenv("PDF_SIGNING_CERT_PEM", raising=False)
    monkeypatch.delenv("PDF_SIGNING_KEY_PEM", raising=False)
    monkeypatch.delenv("PDF_SIGNING_CERT_PATH", raising=False)
    monkeypatch.delenv("PDF_SIGNING_KEY_PATH", raising=False)
    from importlib import reload
    import pdf_pades
    reload(pdf_pades)
    raw = build_pdf_bytes(["hello"], title="t")
    out, ok = pdf_pades.sign_pdf_bytes(raw)
    assert ok is False
    assert out.startswith(b"%PDF-")


def test_pades_with_ephemeral_cert(monkeypatch):
    cert, key = generate_ephemeral_test_pems()
    monkeypatch.setenv("PDF_SIGNING_CERT_PEM", cert)
    monkeypatch.setenv("PDF_SIGNING_KEY_PEM", key)
    from importlib import reload
    import pdf_pades
    reload(pdf_pades)
    raw = build_pdf_bytes(["hello"], title="t")
    out, ok = pdf_pades.sign_pdf_bytes(raw)
    assert ok is True
    assert out.startswith(b"%PDF-")
    assert b"PAdES-B-B" in out
    st = pack_status()
    assert st["pdf_binary"] is True
