"""Model name normalization and alias handling.

The goal is to map heterogeneous names (aider leaderboard names, OpenRouter
ids, vendor API ids) onto a canonical key so benchmark rows and pricing rows
can be joined.
"""

from __future__ import annotations

import re


def slug(name: str) -> str:
    name = re.sub(r"\([^)]*\)", "", name)  # strip (high)/(32k think)/...
    name = re.sub(r"[:/_]", "-", name.lower())
    name = re.sub(r"[^a-z0-9]+", "-", name)
    return name.strip("-")


# Map (source-prefix, model-tail) onto a canonical family bucket.
FAMILY_BY_TOKEN = [
    ("gpt", "openai"),
    ("o1", "openai"),
    ("o3", "openai"),
    ("o4", "openai"),
    ("gpt-oss", "openai"),
    ("codex", "openai"),
    ("claude", "anthropic"),
    ("opus", "anthropic"),
    ("sonnet", "anthropic"),
    ("haiku", "anthropic"),
    ("gemini", "google"),
    ("deepseek", "deepseek"),
    ("glm", "zhipu"),
    ("qwen", "alibaba"),
    ("llama", "meta"),
    ("codestral", "mistral"),
    ("mistral", "mistral"),
    ("grok", "xai"),
    ("command-r", "cohere"),
    ("mini", "minimax"),
    ("kimi", "moonshot"),
    ("apertus", "other"),
]


def family_of(name: str) -> str:
    low = name.lower()
    for token, fam in FAMILY_BY_TOKEN:
        if token in low and token != "mini":
            return fam
        if token == "mini" and "minimax" in low:
            return fam
    # generic heuristics by substring
    if "minimax" in low:
        return "minimax"
    if "qwen" in low:
        return "alibaba"
    if "gpt" in low or "codex" in low or "oss" in low:
        return "openai"
    if "claude" in low:
        return "anthropic"
    if "gemini" in low:
        return "google"
    if "deepseek" in low:
        return "deepseek"
    return "unknown"


def canonical(name: str) -> str:
    """Return a canonical join key for a model display name."""
    return slug(name)


def join_keys(name: str) -> list[str]:
    """Candidate join keys for a model name, from most to least specific.

    Reconciles cross-source naming, e.g. OpenRouter "openai/gpt-5",
    aider "gpt-5 (high)", and vendor ids containing version tokens.
    """
    keys = [slug(name)]
    # strip a leading vendor prefix ("openai/gpt-5" -> "gpt-5")
    if "/" in name:
        tail = name.rsplit("/", 1)[1]
        keys.append(slug(tail))
    # remove a leading known vendor token even without a slash delimiter
    low = name.lower()
    for tok in ("openai", "anthropic", "google", "deepseek", "qwen", "meta",
                "mistral", "xai", "cohere", "minimax", "moonshot", "gemini",
                "aliyun", "alibaba", "zhipu", "baidu", "tencent"):
        if low.startswith(tok) and not low.startswith(tok + "x"):
            rest = name[len(tok):]
            if rest and rest[0:1] in "-_ /:":
                candidate = slug(rest)
                if candidate and candidate not in keys:
                    keys.append(candidate)
    seen = []
    for k in keys:
        if k and k not in seen:
            seen.append(k)
    return seen
