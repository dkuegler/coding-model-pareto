"""Storage helpers: dated data directories and CSV I/O.

All artifacts live under a per-user data directory (never inside the installed
package): `$XDG_DATA_HOME/coding-model-pareto` on Linux (default
`~/.local/share/coding-model-pareto`), `~/Library/Application Support/
coding-model-pareto` on macOS, `%LOCALAPPDATA%\\coding-model-pareto` on
Windows. Override the root with the `CMP_DATA_DIR` environment variable.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path
from datetime import date

APP_NAME = "coding-model-pareto"


def _default_data_root() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    return base / APP_NAME


DATA_ROOT = Path(os.environ.get("CMP_DATA_DIR") or _default_data_root()).expanduser()
DATA_DIR = DATA_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
TABLES_DIR = DATA_DIR / "tables"
MERGED_DIR = DATA_DIR / "merged"
SEED_DIR = DATA_DIR / "seed"
FIGURES_DIR = DATA_ROOT / "figures"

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
