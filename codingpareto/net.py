"""Minimal HTTP helpers with raw snapshot caching."""

from __future__ import annotations

import json
import urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) coding-model-pareto/0.1"


class FetchError(RuntimeError):
    pass


_CACHE: dict[str, bytes] = {}


def get(url: str, timeout: int = 30, headers: dict | None = None,
        use_cache: bool = True) -> bytes:
    if use_cache and url in _CACHE:
        return _CACHE[url]
    h = {"User-Agent": UA, **((headers or {}))}
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
    except Exception as e:
        raise FetchError(f"{url}: {e}") from e
    _CACHE[url] = data
    return data


def get_text(url: str, **kw) -> str:
    return get(url, **kw).decode("utf-8", errors="replace")


def get_json(url: str, **kw):
    return json.loads(get(url, **kw))
