"""Narrative live/fallback merge — no HTTP."""
import asyncio
import os

from copilot import complete_mistral, merge_live_narrative


def test_merge_live_when_model_returns_text():
    out = merge_live_narrative("FALLBACK official", "LIVE rewrite", None)
    assert out["live"] is True
    assert out["degraded"] is False
    assert out["generated"] is True
    assert out["source"] == "mistral"
    assert out["reply"] == "LIVE rewrite"


def test_merge_keeps_fallback_without_key():
    out = merge_live_narrative("FALLBACK official", None, "MISTRAL_API_KEY not configured")
    assert out["live"] is False
    assert out["degraded"] is True
    assert out["generated"] is True
    assert out["source"] == "template"
    assert out["reply"] == "FALLBACK official"


def test_complete_mistral_skips_http_without_key(monkeypatch):
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    text, err = asyncio.run(complete_mistral("system", "user"))
    assert text is None
    assert "not configured" in err
    assert os.environ.get("MISTRAL_API_KEY", "") == ""
