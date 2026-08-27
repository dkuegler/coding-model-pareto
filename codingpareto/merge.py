"""Join benchmark rows with pricing rows and compute derived columns."""

from __future__ import annotations

from .normalize import canonical, family_of, join_keys

MERGED_FIELDS = [
    "model", "provider", "family", "size_b", "benchmark",
    "score", "price_in", "price_out", "price_blended",
    "cost_per_task", "source_bench", "source_price",
]


def _num(v):
    try:
        f = float(v)
        return f if f == f else None
    except (TypeError, ValueError):
        return None


def _index_pricing(price: list[dict]) -> dict[str, dict]:
    idx: dict[str, dict] = {}
    for p in price:
        for key in join_keys(p["model"]):
            if key not in idx:
                idx[key] = p
    return idx


def merge_rows(bench: list[dict], price: list[dict], in_frac: float = 0.1) -> list[dict]:
    price_by_key = _index_pricing(price)

    out = []
    for b in bench:
        mname = b["model"]
        p = None
        for key in join_keys(mname):
            if key in price_by_key:
                p = price_by_key[key]
                break
        pin = _num(p.get("price_in")) if p else None
        pout = _num(p.get("price_out")) if p else None
        size_b = None
        if p and p.get("size_b") is not None:
            size_b = _num(p["size_b"])
        blended = None
        if pin is not None and pout is not None:
            blended = in_frac * pin + (1 - in_frac) * pout
        out.append({
            "model": mname,
            "provider": family_of(mname) if not p else (p.get("provider") or family_of(mname)),
            "family": family_of(mname),
            "size_b": size_b,
            "benchmark": b.get("benchmark", ""),
            "score": _num(b.get("score")),
            "price_in": pin,
            "price_out": pout,
            "price_blended": blended,
            "cost_per_task": _num(b.get("cost_per_task")),
            "source_bench": b.get("source", ""),
            "source_price": p.get("source", "") if p else "",
        })
    return out
