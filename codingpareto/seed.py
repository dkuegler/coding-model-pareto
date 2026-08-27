"""Offline seed data so the pipeline can run without network.

`snapshot_seed()` writes the currently collected (live) data into data/seed.
`load_seed()` reads them back, used when the user runs in --offline mode.
"""

from __future__ import annotations

from . import storage
from .normalize import canonical

SEED_PRICING = storage.SEED_DIR / "pricing.csv"
SEED_BENCH = storage.SEED_DIR / "bench.csv"


def snapshot_seed(pricing: list[dict], bench: list[dict]) -> None:
    storage.write_csv(SEED_PRICING,
                      ["model", "provider", "size_b", "price_in", "price_out", "source"],
                      pricing)
    storage.write_csv(SEED_BENCH,
                      ["model", "benchmark", "score", "cost_per_task", "total_cost",
                       "n_tests", "source"],
                      bench)


def load_seed_pricing() -> list[dict]:
    rows = storage.read_csv(SEED_PRICING)
    for r in rows:
        r["canonical"] = canonical(r.get("model", ""))
    return rows


def load_seed_bench() -> list[dict]:
    rows = storage.read_csv(SEED_BENCH)
    out = []
    for r in rows:
        out.append({**r, "canonical": canonical(r.get("model", ""))})
    return out
