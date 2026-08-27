"""Pricing collectors and registry."""

from __future__ import annotations

from .. import net


def _dollars(v) -> float:
    """OpenRouter returns USD per token; convert to $/1M tokens."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return float("nan")
    return f * 1_000_000.0 if f else float("nan")


def openrouter() -> list[dict]:
    """Fetch the OpenRouter model catalog (prompt + completion pricing)."""
    data = net.get_json("https://openrouter.ai/api/v1/models", timeout=40)
    out = []
    for m in data.get("data", []):
        mid = m.get("id", "")
        if "/" not in mid:
            continue
        vendor = mid.split("/", 1)[0]
        price = m.get("pricing") or {}
        pin = _dollars(price.get("prompt"))
        pout = _dollars(price.get("completion"))
        if not (pin > 0 or pout > 0):
            continue
        arch = m.get("architecture") or {}
        size = arch.get("parameter_count")
        try:
            size_b = round(float(size) / 1e9, 1) if size else None
        except (TypeError, ValueError):
            size_b = None
        out.append({
            "model": mid,
            "provider": vendor,
            "family": "",  # filled in merge
            "size_b": size_b,
            "price_in": pin,
            "price_out": pout,
            "context": m.get("context_length"),
            "source": "openrouter",
        })
    return out


PRICING_COLLECTORS = {"openrouter": openrouter}

ALL_PRICING = sorted(PRICING_COLLECTORS)


def run_all_pricing(col: list[str] | None = None) -> list[dict]:
    rows = []
    for name, fn in PRICING_COLLECTORS.items():
        if col and name not in col:
            continue
        try:
            rows.extend(fn())
        except net.FetchError as e:
            print(f"  [pricing:{name}] skipped: {e}")
    return rows
