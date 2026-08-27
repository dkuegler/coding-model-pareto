"""Coding benchmark sources (pluggable).

Registry: `BENCH_COLLECTORS` maps a source name to a `BenchmarkSource`
instance. To add a benchmark source, implement `collectors/base.BenchmarkSource`
and register it here (or import your module here and add its instance).
"""

from __future__ import annotations

import json
import re

from bs4 import BeautifulSoup

from .. import net, storage
from ..normalize import canonical
from .base import BenchmarkSource

AIDER_URL = "https://aider.chat/docs/leaderboards/"
OPENROUTER_URL = "https://openrouter.ai/api/v1/models"
TBENCH_URL = "https://tbench.ai/leaderboard/terminal-bench/2.1"
SWEBENCH_URL = "https://www.swebench.com/"
LIVECODEBENCH_DATA_URL = "https://livecodebench.github.io/performances_generation.json"
LIVECODEBENCH_URL = "https://livecodebench.github.io/leaderboard.html"
LIVECODEBENCH_PRO_FILE = storage.PROJECT_ROOT / "data" / "livecodebench_pro.json"
BENCHLM_URL = ("https://benchlm.ai/api/data/leaderboard?category=coding"
               "&mode=bench-align-v5")
ARENA_AGENT_CODE_URL = "https://arena.ai/leaderboard/agent?category=code"
ARENA_CODE_URL = "https://arena.ai/leaderboard/code"
LLM_STATS_URL = "https://llm-stats.com/leaderboards/llm-leaderboard"


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip()


def _pct(s: str) -> float | None:
    m = re.search(r"([\d.]+)\s*%", s or "")
    return float(m.group(1)) if m else None


def _usd(s: str) -> float | None:
    m = re.search(r"([\d.]+)", (s or "").replace(",", ""))
    return float(m.group(1)) if m else None


# OpenRouter route suffixes that are pricing/routing variants, not distinct
# models (dropped so display and joins stay clean).
_ROUTE_SUFFIXES = (":batch", ":free", ":floor", ":cpx", ":intel",
                   ":nitro", ":broad", ":short", ":online")


def clean_model_id(model_id: str) -> str:
    for suf in _ROUTE_SUFFIXES:
        if model_id.endswith(suf):
            return model_id[: -len(suf)]
    return model_id


# --------------------------------------------------------------------------- #
# T-Bench (Terminal-Bench 2.1) — tbench.ai
# --------------------------------------------------------------------------- #
def tbench_records(html: str, max_records: int = 500) -> list[dict]:
    """Parse Terminal-Bench 2.1 leaderboard records from tbench.ai RSC HTML.

    Records look like ``{"id":..., "rank":n, "metadata":{...}, "metrics":{...}}``
    and are embedded (escaped) inside ``self.__next_f.push`` RSC chunks.
    """
    blobs = re.findall(r'self\.__next_f\.push\(\[1,\s*"((?:[^"\\]|\\.)*)"\]\)', html)
    txt = "\n".join(b.encode().decode("unicode_escape") for b in blobs)
    dec = json.JSONDecoder()
    out: list[dict] = []
    seen: set[str] = set()
    i = 0
    while len(out) < max_records:
        j = txt.find('{"id":', i)
        if j < 0:
            break
        i = j + 1
        try:
            obj, _ = dec.raw_decode(txt, j)
        except Exception:
            continue
        if not (isinstance(obj, dict) and "metrics" in obj and "metadata" in obj):
            continue
        key = json.dumps(obj, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        out.append(obj)
    return out


class TBenchTerminalBench(BenchmarkSource):
    """T-Bench leaderboard (Terminal-Bench 2.1) hosted on tbench.ai.

    Each row is an agent-on-model run with accuracy (%) and run cost, so it
    carries an accurate per-task cost without needing token pricing.
    """

    name = "tbench_terminal_bench"
    benchmark = "terminal_bench_2_1"
    source_url = TBENCH_URL
    score_label = "Terminal-Bench 2.1 accuracy (%, higher better)"

    def collect(self, n_tests: int | None = None, **kwargs) -> list[dict]:
        html = net.get_text(TBENCH_URL, timeout=90)
        rows = []
        for rec in tbench_records(html):
            meta, met = rec.get("metadata") or {}, rec.get("metrics") or {}
            agent = (meta.get("agent_display") or {}).get("label") or "?"
            model = (meta.get("model_display") or {}).get("label") or "?"
            acc = met.get("accuracy")
            if acc is None:
                continue
            total = met.get("total_cost_usd")
            trials = met.get("n_trials") or 445
            cpt = (total / trials) if total is not None else None
            label = f"{model} [{agent}]"
            rows.append(self.row(label, acc, cost_per_task=cpt, total_cost=total,
                                 n_tests=trials, canonical=canonical(label)))
        return rows


# --------------------------------------------------------------------------- #
# SWE-bench Verified — swebench.com
# --------------------------------------------------------------------------- #
def swebench_data(html: str) -> list[dict]:
    """Return SWE-bench leaderboard categories embedded in swebench.com.

    The page embeds a full JSON array of ``{"name": <category>,
    "results": [...]}`` inside an inline <script>.
    """
    scripts = re.findall(r'<script(?![^>]*src)[^>]*>(.*?)</script>', html, re.S)
    for s in scripts:
        s = s.strip()
        if not s.startswith("["):
            continue
        try:
            data = json.loads(s)
        except Exception:
            continue
        if (isinstance(data, list) and data and isinstance(data[0], dict)
                and "results" in data[0]):
            return data
    return []


class SWEBenchVerified(BenchmarkSource):
    """SWE-bench Verified leaderboard from swebench.com.

    Rows are agent runs with a resolved-% score and total/instance cost, so
    per-task cost is available directly.
    """

    name = "swebench_verified"
    benchmark = "swebench_verified"
    source_url = SWEBENCH_URL
    score_label = "SWE-bench Verified resolved (%, higher better)"
    category = "Verified"

    def collect(self, **kwargs) -> list[dict]:
        html = net.get_text(SWEBENCH_URL, timeout=120)
        rows = []
        for cat in swebench_data(html):
            if cat.get("name") != self.category:
                continue
            for r in cat.get("results") or []:
                resolved = r.get("resolved")
                if resolved is None:
                    continue
                name = r.get("name") or r.get("model_display")
                if not name:
                    continue
                cost = r.get("cost") or r.get("total_cost_usd")
                details = r.get("per_instance_details") or {}
                n = len(details) if details else None
                cpt = r.get("instance_cost")
                if cpt is None and cost is not None and n:
                    cpt = cost / n
                rows.append(self.row(name, resolved, cost_per_task=cpt,
                                     total_cost=cost, n_tests=n,
                                     canonical=canonical(name)))
        return rows


class AiderPolyglot(BenchmarkSource):
    """Aider polyglot leaderboard: pass rate + cost per task (static page)."""

    name = "aider_polyglot"
    benchmark = "polyglot"
    source_url = AIDER_URL
    score_label = "polyglot pass rate (%, higher better)"
    n_tests_default = 225

    def collect(self, n_tests: int | None = None, **kwargs) -> list[dict]:
        n_tests = n_tests or self.n_tests_default
        html = net.get_text(AIDER_URL, timeout=40)
        soup = BeautifulSoup(html, "html.parser")
        table = soup.find("table")
        rows = []
        if not table:
            return rows
        for tr in table.find_all("tr")[1:]:
            cells = [_clean(td.get_text(" ")) for td in tr.find_all(["td", "th"])]
            if len(cells) < 5:
                continue
            name = cells[1]
            if not name:
                continue
            percent = _pct(cells[2])
            total_cost = _usd(cells[3])
            command = cells[4]
            if percent is None:
                continue
            cost_per_task = total_cost / n_tests if total_cost is not None else None
            rows.append(self.row(
                name, percent, command=command,
                cost_per_task=cost_per_task, total_cost=total_cost,
                n_tests=n_tests, canonical=canonical(name)))
        return rows


class OpenRouterAA(BenchmarkSource):
    """OpenRouter model catalog: Artificial Analysis coding index (live).

    OpenRouter publishes per-model benchmark scores, including the Artificial
    Analysis `coding_index` (0-100, higher better), refreshed with the catalog.
    """

    name = "openrouter_aa"
    benchmark = "aa_coding_index"
    source_url = OPENROUTER_URL
    score_label = "Artificial Analysis coding index (0-100, higher better)"

    def collect(self, **kwargs) -> list[dict]:
        data = net.get_json(OPENROUTER_URL, timeout=40)
        return extract_aa_rows(data.get("data", []), self)


# --------------------------------------------------------------------------- #
# RSC helpers (Next.js __next_f.push flight stream, shared with arena.ai)
# --------------------------------------------------------------------------- #
def rsc_text(html: str) -> str:
    """Concatenate the escaped text payloads of `self.__next_f.push` chunks."""
    blobs = re.findall(r'self\.__next_f\.push\(\[1,\s*"((?:[^"\\]|\\.)*)"\]\)', html)
    return "\n".join(b.encode().decode("unicode_escape") for b in blobs)


def rsc_array(html: str, needle: str) -> list:
    """Find the JSON array following `needle` inside the RSC payload."""
    txt = rsc_text(html)
    i = txt.find(needle)
    if i < 0:
        return []
    i = txt.find("[", i)
    if i < 0:
        return []
    try:
        obj, _ = json.JSONDecoder().raw_decode(txt, i)
    except Exception:
        return []
    return obj if isinstance(obj, list) else []


# --------------------------------------------------------------------------- #
# LiveCodeBench (classic + Pro) — livecodebench.github.io
# --------------------------------------------------------------------------- #
def livecodebench_rows(payload: dict) -> list[dict]:
    """Aggregate the LiveCodeBench performances JSON into per-model mean pass@1.

    Rows carry ``{"model", "score" (mean pass@1 %), "n_tests"}``.
    """
    perfs = payload.get("performances") or []
    sums: dict[str, float] = {}
    counts: dict[str, int] = {}
    for p in perfs:
        model = (p.get("model") or "").strip()
        v = p.get("pass@1")
        if not model or v is None:
            continue
        try:
            v = float(v)
        except (TypeError, ValueError):
            continue
        sums[model] = sums.get(model, 0.0) + v
        counts[model] = counts.get(model, 0) + 1
    return [{"model": m, "score": sums[m] / counts[m], "n_tests": counts[m]}
            for m in counts]


class LiveCodeBench(BenchmarkSource):
    """LiveCodeBench classic leaderboard: per-model mean pass@1 (%)."""

    name = "livecodebench_classic"
    benchmark = "livecodebench"
    source_url = LIVECODEBENCH_URL
    score_label = "LiveCodeBench pass@1 (%, higher better)"

    def collect(self, **kwargs) -> list[dict]:
        payload = net.get_json(LIVECODEBENCH_DATA_URL, timeout=120)
        rows = []
        for r in livecodebench_rows(payload):
            rows.append(self.row(r["model"], r["score"], n_tests=r["n_tests"],
                                 canonical=canonical(r["model"])))
        return rows


class LiveCodeBenchPro(BenchmarkSource):
    """LiveCodeBench Pro. No official public leaderboard exists, so scores are
    supplied locally: drop a JSON object in the LiveCodeBench performances
    schema at ``data/livecodebench_pro.json``. Yields nothing when absent."""

    name = "livecodebench_pro"
    benchmark = "livecodebench_pro"
    source_url = "data/livecodebench_pro.json"
    score_label = "LiveCodeBench Pro pass@1 (%, higher better)"

    def collect(self, **kwargs) -> list[dict]:
        if not LIVECODEBENCH_PRO_FILE.exists():
            return []
        payload = storage.read_json(LIVECODEBENCH_PRO_FILE)
        rows = []
        for r in livecodebench_rows(payload):
            rows.append(self.row(r["model"], r["score"], n_tests=r["n_tests"],
                                 canonical=canonical(r["model"])))
        return rows


# --------------------------------------------------------------------------- #
# BenchLM — benchlm.ai (coding category leaderboard, JSON API)
# --------------------------------------------------------------------------- #
def benchlm_rows(data: dict) -> list[dict]:
    """Extract coding-category scores from the BenchLM leaderboard JSON."""
    out = []
    for m in data.get("models") or []:
        coding = (m.get("categoryScores") or {}).get("coding")
        if coding is None:
            continue
        out.append({"model": m.get("model"), "score": coding})
    return out


class BenchLM(BenchmarkSource):
    """BenchLM coding-category leaderboard from benchlm.ai (JSON API)."""

    name = "benchlm"
    benchmark = "benchlm_coding"
    source_url = "https://benchlm.ai/coding"
    score_label = "BenchLM coding category score (%, higher better)"

    def collect(self, **kwargs) -> list[dict]:
        data = net.get_json(BENCHLM_URL, timeout=60)
        rows = []
        for r in benchlm_rows(data):
            rows.append(self.row(r["model"], r["score"],
                                 canonical=canonical(r["model"])))
        return rows


# --------------------------------------------------------------------------- #
# Arena.ai — Agent Arena Code + Code/WebDev arenas
# --------------------------------------------------------------------------- #
class ArenaAgentCode(BenchmarkSource):
    """Arena (arena.ai) Agent Arena, Code category: avg score (%, higher better)."""

    name = "arena_agent_code"
    benchmark = "arena_agent_code"
    source_url = ARENA_AGENT_CODE_URL
    score_label = "Arena Agent Code avg score (%, higher better)"

    def collect(self, **kwargs) -> list[dict]:
        html = net.get_text(ARENA_AGENT_CODE_URL, timeout=90)
        rows = []
        for rec in rsc_array(html, '"rows"'):
            model = rec.get("model") or rec.get("contenderName")
            value = (rec.get("avgScore") or {}).get("value")
            if not model or value is None:
                continue
            rows.append(self.row(model, value * 100.0,
                                 canonical=canonical(model)))
        return rows


class ArenaCode(BenchmarkSource):
    """Arena (arena.ai) Code/WebDev arena: Elo rating (higher better)."""

    name = "arena_code"
    benchmark = "arena_code"
    source_url = ARENA_CODE_URL
    score_label = "Arena Code/WebDev Elo rating (higher better)"

    def collect(self, **kwargs) -> list[dict]:
        html = net.get_text(ARENA_CODE_URL, timeout=90)
        rows = []
        for rec in rsc_array(html, '"entries"'):
            model = rec.get("modelDisplayName") or rec.get("modelKey")
            rating = rec.get("rating")
            if not model or rating is None:
                continue
            rows.append(self.row(model, rating, canonical=canonical(model)))
        return rows


# --------------------------------------------------------------------------- #
# llm-stats.com — llm-stats.com/leaderboards/llm-leaderboard
# --------------------------------------------------------------------------- #
def llm_stats_catalog(html: str) -> list[dict]:
    """Extract the model catalog embedded in the llm-stats.com leaderboard page.

    The page embeds a full catalog array (one dict per model) inside the RSC
    payload; each record carries many ``*_score`` / ``index_*`` fields, so a
    single fetch feeds several benchmark sources at once.
    """
    txt = rsc_text(html)
    i = txt.find('"model_id"')
    if i < 0:
        return []
    j = txt.rfind("[", 0, i)
    while j >= 0:
        try:
            obj, _ = json.JSONDecoder().raw_decode(txt, j)
        except Exception:
            j = txt.rfind("[", 0, j - 1)
            continue
        if (isinstance(obj, list) and obj and isinstance(obj[0], dict)
                and "model_id" in obj[0]):
            return obj
        j = txt.rfind("[", 0, j - 1)
    return []


def llm_stats_rows(catalog: list[dict], field: str, frac: bool = False) -> list[dict]:
    """Turn catalog records into rows for one score field.

    ``frac=True`` rescales a 0-1 fraction to a percentage (matching the
    project's percentage convention, e.g. ``100 - score`` = error %).
    """
    rows = []
    for m in catalog:
        v = m.get(field)
        if v is None:
            continue
        model = m.get("model_id") or m.get("name")
        if not model:
            continue
        rows.append({"model": model,
                     "score": v * 100.0 if frac else float(v)})
    return rows


class _LlmStatsSource(BenchmarkSource):
    """Shared llm-stats.com collector: one score field from the embedded catalog."""

    field: str = ""
    frac: bool = False
    source_url = LLM_STATS_URL
    score_label = "llm-stats.com score (higher better)"

    def collect(self, **kwargs) -> list[dict]:
        html = net.get_text(LLM_STATS_URL, timeout=90)
        rows = []
        for r in llm_stats_rows(llm_stats_catalog(html), self.field, self.frac):
            rows.append(self.row(r["model"], r["score"],
                                 canonical=canonical(r["model"])))
        return rows


class LlmStatsSweBenchVerified(_LlmStatsSource):
    """SWE-bench Verified (llm-stats.com): resolved-% from the model catalog."""

    name = "llmstats_swebench_verified"
    benchmark = "llmstats_swebench_verified"
    field = "swe_bench_verified_score"
    frac = True
    score_label = "SWE-bench Verified (llm-stats.com) (%, higher better)"


class LlmStatsSweBenchPro(_LlmStatsSource):
    """SWE-bench Pro (llm-stats.com): resolved-% from the model catalog."""

    name = "llmstats_swebench_pro"
    benchmark = "llmstats_swebench_pro"
    field = "swe_bench_pro_score"
    frac = True
    score_label = "SWE-bench Pro (llm-stats.com) (%, higher better)"


class LlmStatsSciCode(_LlmStatsSource):
    """SciCode (llm-stats.com): scientific-coding score from the model catalog."""

    name = "llmstats_scicode"
    benchmark = "llmstats_scicode"
    field = "scicode_score"
    frac = True
    score_label = "SciCode (llm-stats.com) (%, higher better)"


class LlmStatsApexAgents(_LlmStatsSource):
    """Apex Agents (llm-stats.com): agentic-coding score from the model catalog."""

    name = "llmstats_apex_agents"
    benchmark = "llmstats_apex_agents"
    field = "apex_agents_score"
    frac = True
    score_label = "Apex Agents (llm-stats.com) (%, higher better)"


class LlmStatsCodingArena(_LlmStatsSource):
    """Coding Arena (llm-stats.com): arena score from the model catalog."""

    name = "llmstats_coding_arena"
    benchmark = "llmstats_coding_arena"
    field = "coding_arena_score"
    score_label = "Coding Arena score (llm-stats.com) (higher better)"


class LlmStatsCodeIndex(_LlmStatsSource):
    """LLM Stats composite code index from the model catalog."""

    name = "llmstats_index_code"
    benchmark = "llmstats_index_code"
    field = "index_code"
    score_label = "LLM Stats code index (higher better)"


def extract_aa_rows(models: list[dict], source: "OpenRouterAA") -> list[dict]:
    """Turn OpenRouter model records into AA coding-index benchmark rows."""
    rows = []
    seen: set[str] = set()
    for m in models:
        aa = (m.get("benchmarks") or {}).get("artificial_analysis") or {}
        coding = aa.get("coding_index")
        if coding is None:
            continue
        mid = clean_model_id(m.get("id", ""))
        if mid in seen:
            continue  # drop routing variants that cleaned to the same id
        seen.add(mid)
        rows.append(source.row(mid, coding, canonical=canonical(mid)))
    return rows


BENCH_COLLECTORS: dict[str, BenchmarkSource] = {
    src.name: src for src in (
        AiderPolyglot(), OpenRouterAA(),
        TBenchTerminalBench(), SWEBenchVerified(),
        LiveCodeBench(), LiveCodeBenchPro(), BenchLM(),
        ArenaAgentCode(), ArenaCode(),
        LlmStatsSweBenchVerified(), LlmStatsSweBenchPro(), LlmStatsSciCode(),
        LlmStatsApexAgents(), LlmStatsCodingArena(), LlmStatsCodeIndex(),
    )
}

ALL_BENCH = sorted(BENCH_COLLECTORS)


def run_all_bench(names: list[str] | None = None,
                  n_tests: int = 225) -> list[dict]:
    names = names or list(BENCH_COLLECTORS)
    rows = []
    for name in names:
        src = BENCH_COLLECTORS.get(name)
        if src is None:
            print(f"  [bench:{name}] unknown source (known: {sorted(BENCH_COLLECTORS)})")
            continue
        try:
            rows.extend(src.collect(n_tests=n_tests))
        except net.FetchError as e:
            print(f"  [bench:{name}] skipped: {e}")
    return rows