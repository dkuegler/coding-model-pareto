"""Storage helpers: dated data directories and CSV I/O."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from datetime import date

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
TABLES_DIR = DATA_DIR / "tables"
MERGED_DIR = DATA_DIR / "merged"
SEED_DIR = DATA_DIR / "seed"
FIGURES_DIR = PROJECT_ROOT / "figures"

for _d in (RAW_DIR, TABLES_DIR, MERGED_DIR, SEED_DIR, FIGURES_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def today() -> str:
    return date.today().isoformat()


def raw_subdir(d: str | None = None) -> Path:
    p = RAW_DIR / (d or today())
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_json(path: Path, payload) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, default=str))
    tmp.replace(path)


def read_json(path: Path):
    return json.loads(path.read_text())


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})
    tmp.replace(path)


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _fmt(v) -> str:
    if isinstance(v, float):
        return f"{v:.4f}"
    return str(v)


def write_table(fieldnames, rows, prefix: str, day: str | None = None) -> Path:
    day = day or today()
    path = TABLES_DIR / f"{day}_{prefix}.csv"
    write_csv(path, fieldnames, rows)
    return path


def write_merged(fieldnames, rows, day: str | None = None) -> Path:
    day = day or today()
    path = MERGED_DIR / f"{day}_combined.csv"
    write_csv(path, fieldnames, rows)
    return path
