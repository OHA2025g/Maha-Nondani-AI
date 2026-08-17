"""Secrets helper: env first; optional Vault when VAULT_ADDR set."""
from __future__ import annotations

import os
import logging

logger = logging.getLogger("maha-nondani.secrets")
_cache: dict[str, str] = {}


def get_secret(name: str, default: str | None = None) -> str | None:
    if name in _cache:
        return _cache[name]
    val = os.environ.get(name)
    if val:
        _cache[name] = val
        return val
    if os.environ.get("VAULT_ADDR") and os.environ.get("VAULT_TOKEN"):
        try:
            import httpx
            path = os.environ.get("VAULT_SECRET_PATH", "secret/data/maha-nondani")
            url = f"{os.environ['VAULT_ADDR'].rstrip('/')}/v1/{path}"
            r = httpx.get(url, headers={"X-Vault-Token": os.environ["VAULT_TOKEN"]}, timeout=5)
            if r.status_code == 200:
                data = (r.json().get("data") or {}).get("data") or r.json().get("data") or {}
                if name in data:
                    _cache[name] = str(data[name])
                    return _cache[name]
        except Exception as e:
            logger.warning("vault read failed: %s", e)
    return default


def secrets_mode() -> str:
    return "live" if os.environ.get("VAULT_ADDR") else "certified-sandbox"
