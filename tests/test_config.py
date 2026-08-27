import os

import pytest

from codingpareto import config


def test_resolve_no_model_noninteractive_fails(monkeypatch):
    for k in ("CMP_AI_PROVIDER", "CMP_AI_MODEL", "CMP_AI_BASE_URL", "CMP_AI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(config.sys.stdin, "isatty", lambda: False)
    with pytest.raises(config.ConfigError):
        config.resolve_ai(allow_prompt=False)


def test_resolve_from_env(monkeypatch):
    monkeypatch.delenv("CMP_AI_PROVIDER", raising=False)
    monkeypatch.delenv("CMP_AI_MODEL", raising=False)
    monkeypatch.delenv("CMP_AI_BASE_URL", raising=False)
    monkeypatch.delenv("CMP_AI_API_KEY", raising=False)
    monkeypatch.setenv("CMP_AI_PROVIDER", "acme")
    monkeypatch.setenv("CMP_AI_MODEL", "acme/code-1")
    monkeypatch.setenv("CMP_AI_BASE_URL", "https://api.acme.test/v1")
    monkeypatch.setenv("CMP_AI_API_KEY", "k")
    r = config.resolve_ai(allow_prompt=False)
    assert r["provider"] == "acme"
    assert r["model"] == "code-1"
    assert r["base_url"] == "https://api.acme.test/v1"
    assert r["api_key"] == "k"


def test_compound_provider_model_flag():
    r = config.resolve_ai(provider="acme", model="acme/code-1",
                          base_url="https://x/v1", api_key="k", allow_prompt=False)
    assert r["provider"] == "acme"
    assert r["model"] == "code-1"