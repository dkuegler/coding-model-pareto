"""Provider configuration: from .env, CLI-visible env vars, and opencode.

Priority is given to explicit user input over discovery:

  1. command line arguments (handled by the CLI)
  2. environment variables (optionally loaded from a local `.env` file)
  3. the opencode configuration (`~/.config/opencode/opencode.jsonc`)
  4. an interactive picker when stdin is a terminal (otherwise an error)

Nothing is hardcoded: no built-in provider/endpoint/model defaults.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ENV_PREFIX = "CMP_"


class ConfigError(RuntimeError):
    pass


# --------------------------------------------------------------------------- #
# .env support (tiny stdlib loader, no dependency)
# --------------------------------------------------------------------------- #
def load_dotenv(path: str | Path = ".env") -> None:
    p = Path(path).expanduser()
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip().strip("\"'")
        if key:
            os.environ.setdefault(key, val)


# --------------------------------------------------------------------------- #
# opencode config discovery (JSONC)
# --------------------------------------------------------------------------- #
def _jsonc_strip(text: str) -> str:
    out = []
    in_str = False
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            in_str = not in_str
            out.append(c)
            i += 1
            continue
        if not in_str and c == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if not in_str and c == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(c)
        i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def opencode_config_path() -> Path:
    p = Path(os.environ.get("OPENCODE_CONFIG", "")).expanduser()
    if p.exists() and p.is_file():
        return p
    for cand in (Path.home() / ".config/opencode/opencode.jsonc",
                 Path.home() / ".config/opencode/opencode.json"):
        if cand.exists() and cand.is_file():
            return cand
    return Path.home() / ".config/opencode/opencode.jsonc"


def load_opencode_conf() -> dict:
    p = opencode_config_path()
    if not p.exists():
        return {}
    try:
        return json.loads(_jsonc_strip(p.read_text()))
    except Exception:
        return {}


# --------------------------------------------------------------------------- #
# Provider resolution
# --------------------------------------------------------------------------- #
def _env_providers() -> dict:
    """Providers declared via CMP_<NAME>_BASE_URL / _API_KEY environment vars."""
    out: dict[str, dict] = {}
    for key, val in os.environ.items():
        if not key.startswith(ENV_PREFIX) or not key.endswith("_BASE_URL"):
            continue
        name = key[len(ENV_PREFIX):-len("_BASE_URL")].lower()
        api = os.environ.get(f"{ENV_PREFIX}{name}_API_KEY")
        out[name] = {"base_url": val, "api_key": api}
    return out


def _opencode_providers() -> dict:
    out: dict[str, dict] = {}
    conf = load_opencode_conf()
    for name, block in (conf.get("provider") or {}).items():
        opts = block.get("options") or block
        base_url = opts.get("baseURL") or opts.get("base_url")
        api_key = opts.get("apiKey") or opts.get("api_key")
        if base_url:
            out[name.lower()] = {"base_url": base_url, "api_key": api_key}
    return out


def ai_providers() -> dict[str, dict]:
    """All known openai-compatible providers."""
    merged: dict[str, dict] = {}
    for name, info in _env_providers().items():
        merged[name] = info
    for name, info in _opencode_providers().items():
        merged.setdefault(name, info)
    return merged


def list_models(provider: dict, timeout: int = 30) -> list[str]:
    """List model ids served by an openai-compatible provider."""
    req = urllib.request.Request(
        provider["base_url"].rstrip("/") + "/models",
        headers={"Authorization": f"Bearer {provider['api_key'] or ''}"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    return [m["id"] for m in data.get("data", [])]


def default_from_opencode() -> tuple[str | None, str | None]:
    conf = load_opencode_conf()
    m = conf.get("model")
    if m and "/" in m:
        prov, _, model = m.partition("/")
        return prov, model
    return None, None


# --------------------------------------------------------------------------- #
# Active AI endpoint selection
# --------------------------------------------------------------------------- #
def _env_ai() -> dict:
    return {
        "provider": os.environ.get("CMP_AI_PROVIDER"),
        "model": os.environ.get("CMP_AI_MODEL"),
        "base_url": os.environ.get("CMP_AI_BASE_URL"),
        "api_key": os.environ.get("CMP_AI_API_KEY"),
    }


def _interactive_prompt(purpose: str, suggested_provider: str | None = None,
                        suggested_model: str | None = None) -> dict:
    """Interactive provider/model picker (only called when stdin is a TTY)."""
    providers = ai_providers()
    if not providers:
        raise ConfigError("no providers available (set CMP_<NAME>_BASE_URL or a "
                          "provider in the opencode config)")
    names = sorted(providers)
    def_idx = max(0, names.index(suggested_provider.lower())) \
        if suggested_provider and suggested_provider.lower() in names else 0
    print(f"Select an AI provider for {purpose}:")
    for i, n in enumerate(names, 1):
        arrow = " (current)" if n == names[def_idx] else ""
        print(f"  {i}. {n}  ({providers[n]['base_url']}){arrow}")
    choice = input(f"provider [{names[def_idx]}]: ").strip() or names[def_idx]
    name = names[int(choice) - 1] if choice.isdigit() and 1 <= int(choice) <= len(names) else choice.lower()
    prov = providers.get(name) or providers.get(name.lower())
    if not prov:
        raise ConfigError(f"unknown provider {choice!r}")

    print(f"Fetching model list from {name} ...")
    try:
        models = list_models(prov)
    except Exception as e:
        print(f"  (could not list models: {e}; enter a model id manually)")
        models = []

    if models:
        print(f"  {len(models)} models available. Select one:")
        for i, m in enumerate(models, 1):
            tag = " (suggested)" if m == suggested_model else ""
            print(f"    {i}. {m}{tag}")
        choice = input(f"model [1]: ").strip()
        if not choice:
            model = suggested_model or models[0]
        elif choice.isdigit() and 1 <= int(choice) <= len(models):
            model = models[int(choice) - 1]
        else:
            model = choice
    else:
        model = input("model id: ").strip()
    return {"provider": name, "model": model, **prov, "base_url": prov["base_url"],
            "api_key": prov.get("api_key")}


def resolve_ai(provider: str | None = None, model: str | None = None,
               base_url: str | None = None, api_key: str | None = None,
               purpose: str = "AI assistance", allow_prompt: bool | None = None) -> dict:
    """Resolve the active (provider, model, base_url, api_key).

    Omitted fields are filled from, in order: .env/env vars, a compound
    `provider/model` string, and — only when neither is supplied and stdin is a
    terminal — an interactive picker (suggesting the opencode default model).
    With prompting disabled and no explicit selection, this raises ConfigError.
    """
    load_dotenv()
    env = _env_ai()
    provider = provider or env["provider"]
    model = model or env["model"]
    base_url = base_url or env["base_url"]
    api_key = api_key or env["api_key"]

    # accept a compound "provider/model" on the command line
    if model and "/" in str(model):
        p, _, m = str(model).partition("/")
        if not provider or p == provider:
            provider = provider or p
            model = m

    oc_provider, oc_model = default_from_opencode()

    missing_provider = not provider
    missing_model = not model
    if missing_provider or missing_model:
        inter = allow_prompt if allow_prompt is not None else sys.stdin.isatty()
        if inter:
            return _interactive_prompt(purpose, oc_provider, oc_model)
        hint = ""
        if missing_provider:
            hint = "Pass --provider, set CMP_AI_PROVIDER (or a .env file), "
        if missing_model:
            hint += "Pass --model, set CMP_AI_MODEL (or a .env file), "
        raise ConfigError(hint + "or run interactively so a model can be selected. "
                          f"(stdin is not a terminal: {purpose})")

    if not base_url or not api_key:
        info = ai_providers().get(provider.lower(), {})
        base_url = base_url or info.get("base_url")
        api_key = api_key or info.get("api_key")
        if not base_url:
            raise ConfigError(f"provider {provider!r} has no base URL configured "
                              f"(set CMP_{provider.upper().replace('-', '_')}_BASE_URL "
                              f"or add it to the opencode config)")

    return {"provider": provider, "model": model,
            "base_url": base_url, "api_key": api_key}