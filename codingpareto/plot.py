"""Render the Pareto frontier figure with matplotlib."""

from __future__ import annotations

from datetime import date

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .frontier import pareto_frontier, Point  # noqa: E402
from . import storage  # noqa: E402

METRIC_LABELS = {
    "cost_per_task": "Cost per coding task (USD)",
    "price_out": "Price per 1M output tokens (USD)",
    "price_blended": "Price per 1M blended tokens (USD)",
}

# Stable-ish color per family.
FAMILY_COLORS = {
    "openai": "#10a37f", "anthropic": "#d97757", "google": "#4285f4",
    "deepseek": "#4d6bfe", "alibaba": "#7c3aed", "meta": "#047857",
    "mistral": "#f59e0b", "xai": "#111111", "zhipu": "#dc2626",
    "cohere": "#0891b2", "minimax": "#db2777", "moonshot": "#64748b",
    "other": "#9ca3af", "unknown": "#9ca3af",
}

SOURCE_LABELS = {
    "aider": "Aider Polyglot leaderboard — aider.chat/docs/leaderboards",
    "openrouter": "OpenRouter model catalog — openrouter.ai/api/v1/models",
    "openrouter_aa": "Artificial Analysis coding index via OpenRouter — "
                     "openrouter.ai/api/v1/models",
    "tbench_terminal_bench": "Terminal-Bench 2.1 leaderboard — tbench.ai"
                             "/leaderboard/terminal-bench/2.1",
    "swebench_verified": "SWE-bench Verified leaderboard — swebench.com",
    "livecodebench_classic": "LiveCodeBench leaderboard — livecodebench.github.io",
    "livecodebench_pro": "LiveCodeBench Pro (user-supplied scores) — "
                         "data/livecodebench_pro.json",
    "benchlm": "BenchLM coding category leaderboard — benchlm.ai/coding",
    "arena_agent_code": "Arena Agent Code leaderboard — arena.ai/leaderboard/agent",
    "arena_code": "Arena Code/WebDev leaderboard — arena.ai/leaderboard/code",
    "llmstats_swebench_verified": "SWE-bench Verified (llm-stats.com) — "
                                  "llm-stats.com/benchmarks/swe-bench-verified",
    "llmstats_swebench_pro": "SWE-bench Pro (llm-stats.com) — "
                             "llm-stats.com/benchmarks/swe-bench-pro",
    "llmstats_scicode": "SciCode (llm-stats.com) — llm-stats.com/benchmarks/scicode",
    "llmstats_apex_agents": "Apex Agents (llm-stats.com) — "
                            "llm-stats.com/benchmarks/apex-agents",
    "llmstats_coding_arena": "Coding Arena (llm-stats.com) — "
                             "llm-stats.com/leaderboards/llm-leaderboard",
    "llmstats_index_code": "LLM Stats composite code index — "
                           "llm-stats.com/leaderboards/llm-leaderboard",
}

AI_SOURCE_PREFIX = "ai:"


def _source_caption(rows: list[dict], day: str) -> str:
    bench = sorted({r.get("source_bench", "") for r in rows if r.get("source_bench")})
    price = sorted({r.get("source_price", "") for r in rows if r.get("source_price")})
    bench_txt = "; ".join(SOURCE_LABELS.get(s, s) for s in bench) or "n/a"
    price_parts = []
    for s in price:
        if s.startswith(AI_SOURCE_PREFIX):
            price_parts.append(f"AI-estimated token prices ({s[len(AI_SOURCE_PREFIX):]})")
        else:
            price_parts.append(SOURCE_LABELS.get(s, s))
    price_txt = "; ".join(price_parts) or "n/a"
    return (f"Sources [{day}]:  Benchmark scores — {bench_txt}   |   "
            f"Token pricing — {price_txt}")


def _inverted_score(r: dict) -> float:
    """Benchmark as a one-sided error: smaller is better (100 - score %)."""
    try:
        return 100.0 - float(r["score"])
    except (TypeError, ValueError):
        return float("nan")


def frontier_points(rows: list[dict], metric: str) -> list[Point]:
    pts = []
    for r in rows:
        err = _inverted_score(r)
        try:
            cost = float(r[metric])
        except (TypeError, ValueError):
            continue
        if err != err:
            continue
        pts.append(Point(key=r.get("model", ""), score=err, cost=cost, data=r))
    return pareto_frontier(pts)


def plot_pareto(rows: list[dict], metric: str, benchmark: str,
                day: str | None = None) -> dict:
    day = day or date.today().isoformat()
    fig, ax = plt.subplots(figsize=(12, 8))
    ax.set_xscale("log")

    # Scatter all points (inverted benchmark: smaller error is better)
    for fam in sorted({r.get("family", "unknown") for r in rows}):
        sub = [r for r in rows if r.get("family") == fam]
        xs = [_safe(r[metric]) for r in sub]
        ys = [_inverted_score(r) for r in sub]
        ax.scatter(xs, ys, s=60, alpha=0.65,
                   color=FAMILY_COLORS.get(fam, "#9ca3af"),
                   label=fam, edgecolors="none")

    # Annotate every model
    for r in rows:
        x, y = _safe(r[metric]), _inverted_score(r)
        if x != x or y != y:
            continue
        ax.annotate(r.get("model", ""), (x, y), textcoords="offset points",
                    xytext=(0, 4), ha="center", va="bottom",
                    fontsize=5.5, color="#333", alpha=0.85, zorder=7)

    # Frontier (minimize cost and benchmark error)
    fpts = frontier_points(rows, metric)
    fx = [p.cost for p in fpts]
    fy = [p.score for p in fpts]
    ax.plot(fx, fy, "-", color="#ef4444", lw=2.0, zorder=5, label="Pareto frontier")
    ax.scatter(fx, fy, s=90, color="#ef4444", zorder=6, edgecolors="white", linewidths=1.0)

    ax.set_xlabel(METRIC_LABELS.get(metric, metric))
    ax.set_ylabel("Coding benchmark error (100 - score %, lower better)")
    ax.set_title(f"Model Performance vs Price — {benchmark} Pareto frontier")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(loc="lower right", fontsize=8)

    fig.text(0.5, 0.008, _source_caption(rows, day), ha="center", va="bottom",
             fontsize=6.8, color="#555", wrap=True)
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    figpath = storage.FIGURES_DIR / f"{day}_pareto_{benchmark}-{metric}.png"
    fig.savefig(figpath, dpi=150)
    fig.savefig(figpath.with_suffix(".svg"))
    plt.close(fig)

    on_frontier = {p.key for p in fpts}
    return {"figure": str(figpath), "frontier": [p.key for p in fpts],
            "n_frontier": len(fpts), "on_frontier": on_frontier}


def _safe(v):
    try:
        f = float(v)
        return f if f == f else float("nan")
    except (TypeError, ValueError):
        return float("nan")
