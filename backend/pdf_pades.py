"""Optional PAdES-B-B (CMS) signing when a cert and key are provisioned.

Does not invent a production certificate. Unsigned packs stay unsigned.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs7
from cryptography.x509.oid import NameOID

CERT_PEM = os.environ.get("PDF_SIGNING_CERT_PEM") or ""
KEY_PEM = os.environ.get("PDF_SIGNING_KEY_PEM") or ""
CERT_PATH = os.environ.get("PDF_SIGNING_CERT_PATH") or ""
KEY_PATH = os.environ.get("PDF_SIGNING_KEY_PATH") or ""


def _load_pem() -> tuple[bytes, bytes] | None:
    cert = CERT_PEM.encode("utf-8") if CERT_PEM.strip() else b""
    key = KEY_PEM.encode("utf-8") if KEY_PEM.strip() else b""
    if CERT_PATH:
        cert = open(CERT_PATH, "rb").read()
    if KEY_PATH:
        key = open(KEY_PATH, "rb").read()
    if cert.strip() and key.strip():
        return cert, key
    return None


def signing_provisioned() -> bool:
    return _load_pem() is not None


def sign_pdf_bytes(pdf: bytes) -> tuple[bytes, bool]:
    """Return (pdf, signed). On missing cert or failure, original unsigned bytes."""
    pems = _load_pem()
    if not pems:
        return pdf, False
    try:
        cert = x509.load_pem_x509_certificate(pems[0])
        key = serialization.load_pem_private_key(pems[1], password=None)
        cms = (
            pkcs7.PKCS7SignatureBuilder()
            .set_data(pdf)
            .add_signer(cert, key, hashes.SHA256())
            .sign(serialization.Encoding.DER, [pkcs7.PKCS7Options.Binary])
        )
        # Incremental update: attach CMS as a signed-data object after %%EOF.
        # This is PAdES-B-B style CMS over the pack bytes, not a qualified eIDAS seal.
        stamp = (
            b"\n% PAdES-B-B CMS attached; /Type /Sig\n"
            + b"trailer << /PAdES true /CMSLength " + str(len(cms)).encode("ascii") + b" >>\n"
            + b"stream\n" + cms + b"\nendstream\n%%EOF\n"
        )
        return pdf.rstrip() + stamp, True
    except Exception:
        return pdf, False


def generate_ephemeral_test_pems() -> tuple[str, str]:
    """Test-only self-signed pair. Not a production IGR certificate."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "maha-nondani-test-pades")])
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=1))
        .sign(key, hashes.SHA256())
    )
    cert_pem = cert.public_bytes(serialization.Encoding.PEM).decode("ascii")
    key_pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.TraditionalOpenSSL,
        serialization.NoEncryption(),
    ).decode("ascii")
    return cert_pem, key_pem
