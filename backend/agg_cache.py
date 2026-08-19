"""Optional Redis cache for metric aggregations. Live compute if Redis is unset or down."""
from __future__ import annotations

import hashlib
import json
import logging
import os

try:
    import redis as redis_lib
except ImportError:
    redis_lib = None

log = logging.getLogger("maha.cache")

TTL_SEC = int(os.environ.get("METRIC_CACHE_TTL", "60"))
REDIS_URL = os.environ.get("REDIS_URL") or ""

_client = None
_client_failed = False


def cache_status() -> dict:
    return {
        "enabled": bool(REDIS_URL) and not _client_failed,
        "backend": "redis" if REDIS_URL else "none",
        "ttl_sec": TTL_SEC,
        "note": "Aggregations stay live when REDIS_URL is unset or Redis is unreachable.",
    }


def _redis():
    global _client, _client_failed
    if not REDIS_URL or _client_failed:
        return None
    if _client is not None:
        return _client
    try:
        if redis_lib is None:
            raise RuntimeError("redis package not installed")
        _client = redis_lib.Redis.from_url(REDIS_URL, decode_responses=True, socket_timeout=0.4)
        _client.ping()
        return _client
    except Exception as exc:
        _client_failed = True
        log.info("metric cache disabled: %s", exc)
        return None


def cache_key(metric_id: str, scope: dict | None, extra: dict | None = None) -> str:
    payload = {"id": metric_id, "scope": scope or {}, "extra": extra or {}}
    blob = json.dumps(payload, sort_keys=True, default=str)
    return "mn:metric:" + hashlib.sha256(blob.encode("utf-8")).hexdigest()[:40]


def cache_get(key: str):
    r = _redis()
    if r is None:
        return None
    try:
        raw = r.get(key)
        return json.loads(raw) if raw else None
    except Exception:
        return None


def cache_set(key: str, value: dict, ttl: int | None = None) -> None:
    r = _redis()
    if r is None:
        return
    try:
        r.setex(key, ttl if ttl is not None else TTL_SEC, json.dumps(value, default=str))
    except Exception:
        return
