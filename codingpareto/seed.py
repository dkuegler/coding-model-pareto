"""Offline seed data so the pipeline can run without network.

`snapshot_seed()` writes the currently collected (live) data into the seed
directory of the user data root (`--make-seed`). The loaders read from that
directory, falling back to the seed snapshot bundled with the package so
`--offline` works on a fresh install.
"""

from __future__ import annotations

from pathlib import Path

from . import storage
from .normalize import canonical

_BUNDLED_SEED_DIR = Path(__file__).resolve().parent / "_seed"

SEED_PRICING = storage.SEED_DIR / "pricing.csv"
SEED_BENCH = storage.SEED_DIR / "bench.csv"


def _seed_path(local: Path) -> Path:
    return local if local.exists() else _BUNDLED_SEED_DIR / local.name


def snapshot_seed(pricing: list[dict], bench: list[dict]) -> None:
    storage.write_csv(SEED_PRICING,
                      ["model", "provider", "size_b", "price_in", "price_out", "source"],
                      pricing)
    storage.write_csv(SEED_BENCH,
                      ["model", "benchmark", "score", "cost_per_task", "total_cost",
                       "n_tests", "source"],
                      bench)


def load_seed_pricing() -> list[dict]:
    rows = storage.read_csv(_seed_path(SEED_PRICING))
    for r in rows:
        r["canonical"] = canonical(r.get("model", ""))
    return rows


def load_seed_bench() -> list[dict]:
    rows = storage.read_csv(_seed_path(SEED_BENCH))
    out = []
    for r in rows:
        out.append({**r, "canonical": canonical(r.get("model", ""))})
    return out
