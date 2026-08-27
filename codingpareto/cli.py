"""Command line entry point."""

from __future__ import annotations

import argparse
import sys

from . import ai as ai_mod
from . import config, merge, seed
from . import storage
from .collectors import run_all_bench, run_all_pricing, BENCH_COLLECTORS
from .normalize import join_keys
from .plot import plot_pareto


def _day_arg(s: str) -> str:
    import datetime
    try:
        datetime.date.fromisoformat(s)
        return s
    except ValueError:
        raise argparse.ArgumentTypeError(f"bad date {s!r} (use YYYY-MM-DD)")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pareto",
        description="LLM coding-performance vs price Pareto frontier generator.",
    )
    p.add_argument("--benchmark", default="aider_polyglot,openrouter_aa,tbench_terminal_bench,swebench_verified,livecodebench_classic,livecodebench_pro,benchlm,arena_agent_code,arena_code,llmstats_swebench_verified,llmstats_swebench_pro,llmstats_scicode,llmstats_apex_agents,llmstats_coding_arena,llmstats_index_code",
                   help="comma-separated benchmark collector(s) to run "
                        f"(available: {', '.join(sorted(BENCH_COLLECTORS))})")
    p.add_argument("--plot-benchmark", default=None,
                   help="which collected benchmark to plot and show on the frontier "
                        f"(default: first of --benchmark)")
    p.add_argument("--all-plots", action="store_true",
                   help="render a Pareto figure for every collected benchmark")
    p.add_argument("--metric", default=None,
                   choices=["cost_per_task", "price_out", "price_blended"],
                   help="price axis metric (default: cost_per_task for per-task "
                        "benchmarks, price_out for token-index benchmarks)")
    p.add_argument("--n-tests", type=int, default=225,
                   help="number of tasks in the benchmark run (for cost/task)")
    p.add_argument("--in-frac", type=float, default=0.1,
                   help="input token fraction for blended price")
    p.add_argument("--offline", action="store_true",
                   help="use seed data instead of scraping the internet")
    p.add_argument("--make-seed", action="store_true",
                    help="after collecting, snapshot data into the seed "
                         "directory of the user data root for offline use")
    p.add_argument("--day", type=_day_arg, default=None, help="date tag (YYYY-MM-DD)")
    p.add_argument("--ai", action="store_true", help="enable AI assistance")
    p.add_argument("--ai-mode", default="all", choices=["estimate", "analysis", "all"])
    p.add_argument("--verify-figure", action="store_true",
                   help="have a multimodal coding model verify the figure")
    p.add_argument("--verify-figure-path", default=None,
                   help="figure path to verify (default: the generated figure)")
    p.add_argument("--no-interactive", action="store_true",
                   help="fail instead of prompting when no AI model is specified")
    p.add_argument("--provider", default=None, help="AI provider name")
    p.add_argument("--model", default=None, help="AI model id")
    p.add_argument("--base-url", default=None, help="AI base URL override")
    p.add_argument("--api-key", default=None, help="AI API key override")
    p.add_argument("--verify-provider", default=None,
                   help="provider for --verify-figure (default: --provider)")
    p.add_argument("--verify-model", default=None,
                   help="multimodal model for --verify-figure (default: CMP_AI_VERIFY_MODEL)")
    return p


def _resolve_ai(args, purpose: str) -> ai_mod.AIClient | None:
    try:
        r = config.resolve_ai(args.provider, args.model, args.base_url, args.api_key,
                              purpose=purpose, allow_prompt=not args.no_interactive)
    except config.ConfigError as e:
        print(f"[ai] error: {e}")
        return None
    client = ai_mod.AIClient(r["provider"], r["model"], r["base_url"], r["api_key"])
    print(f"[ai] {client.provider}/{client.model} @ {client.base_url}")
    return client


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    day = args.day or storage.today()

    ai = _resolve_ai(args, "AI assistance") if args.ai else None
    if args.ai and ai is None:
        return 1

    # ---- Collect ----
    bench_names = [b.strip() for b in args.benchmark.split(",") if b.strip()]
    if args.offline:
        print("[collect] offline mode: loading seed data")
        bench = seed.load_seed_bench()
        price = seed.load_seed_pricing()
        raw = False
    else:
        print(f"[collect] scraping benchmark + pricing sources...")
        bench = run_all_bench(bench_names, n_tests=args.n_tests)
        price = run_all_pricing(None)
        raw = True

    # ---- AI: estimate missing prices ----
    if ai and args.ai_mode in ("estimate", "all"):
        have = {r["model"]: (merge._num(r.get("price_out")) is not None) for r in price}
        to_fill = [b["model"] for b in bench if not have.get(b["model"])]
        if to_fill:
            print(f"[ai] estimating missing prices for {len(to_fill)} models...")
            est = ai.estimate_prices([(m, "") for m in to_fill])
            filled = 0
            for m, v in est.items():
                mk = set(join_keys(m))
                for b in bench:
                    if not have.get(b["model"]) and mk.intersection(join_keys(b["model"])):
                        price.append({"model": b["model"], "provider": "",
                                      "size_b": None, "price_in": float("nan"),
                                      "price_out": v, "source": f"ai:{ai.model}"})
                        have[b["model"]] = True
                        filled += 1
            print(f"[ai] filled {filled} prices from model estimates")

    # ---- Store dated tables (online) ----
    if raw:
        bench_path = storage.write_table(
            ["model", "benchmark", "score", "cost_per_task", "total_cost",
             "n_tests", "source", "canonical"], bench, "benchmarks", day)
        price_path = storage.write_table(
            ["model", "provider", "size_b", "price_in", "price_out", "context", "source"],
            price, "pricing", day)
        print(f"[data] {bench_path}")
        print(f"[data] {price_path}")
        if args.make_seed:
            seed.snapshot_seed(price, [{k: b.get(k) for k in
                                        ("model", "benchmark", "score", "cost_per_task",
                                         "total_cost", "n_tests", "source")} for b in bench])
            print(f"[seed] snapshot -> {storage.SEED_DIR}")

    # ---- Merge ----
    rows = merge.merge_rows(bench, price, in_frac=args.in_frac)
    merged_path = storage.write_merged(merge.MERGED_FIELDS, rows, day)
    print(f"[data] {merged_path} ({len(rows)} rows)")

    # ---- Plot ----
    def pick_metric(plotable: list[dict]) -> str:
        if args.metric:
            return args.metric
        has_cost = any(r.get("cost_per_task") is not None for r in plotable)
        return "cost_per_task" if has_cost else "price_out"

    # primary figure (used for AI analysis / verification)
    primary: dict = {"label": None, "metric": None, "plotable": [], "result": None}
    if args.all_plots:
        labels = sorted({r["benchmark"] for r in rows if r.get("benchmark")})
        for label in labels:
            plotable = [r for r in rows if r["benchmark"] == label]
            metric = pick_metric(plotable)
            result = plot_pareto(plotable, metric, label, day)
            print(f"[fig] {result['figure']}")
            if primary["result"] is None:
                primary = {"label": label, "metric": metric,
                           "plotable": plotable, "result": result}
    else:
        plot_src_name = args.plot_benchmark or bench_names[0]
        plot_src = BENCH_COLLECTORS.get(plot_src_name)
        bench_label = plot_src.benchmark if plot_src else (bench[0].get("benchmark")
                                                           if bench else "polyglot")
        plotable = [r for r in rows if r["benchmark"] == bench_label]
        metric = pick_metric(plotable)
        result = plot_pareto(plotable, metric, bench_label, day)
        print(f"[fig] {result['figure']}")
        print(f"[fig] frontier ({result['n_frontier']} models) on {bench_label}:")
        for name in result["frontier"]:
            print(f"      - {name}")
        primary = {"label": bench_label, "metric": metric,
                   "plotable": plotable, "result": result}

    # ---- AI: analysis ----
    if ai and args.ai_mode in ("analysis", "all"):
        frontier_rows = [r for r in primary["plotable"]
                         if r["model"] in primary["result"]["on_frontier"]]
        try:
            text = ai.write_analysis(frontier_rows, primary["label"],
                                     primary["metric"])
            ap = storage.FIGURES_DIR / f"{day}_analysis.md"
            ap.write_text(text)
            print(f"[ai] analysis -> {ap}")
        except Exception as e:
            print(f"[ai] analysis failed: {e}")

    # ---- Verification (delegated to a multimodal model) ----
    if args.verify_figure:
        return run_verification(args,
                                args.verify_figure_path or primary["result"]["figure"])

    return 0


def run_verification(args, path: str) -> int:
    import os
    from .vision import verify_figure
    provider = args.provider or os.environ.get("CMP_AI_VERIFY_PROVIDER")
    model = args.model or os.environ.get("CMP_AI_VERIFY_MODEL")
    try:
        r = config.resolve_ai(provider, model, args.base_url, args.api_key,
                              purpose="figure verification",
                              allow_prompt=not args.no_interactive)
    except config.ConfigError as e:
        print(f"[verify] error: {e}")
        return 1
    print(f"[verify] {r['provider']}/{r['model']} @ {r['base_url']}")
    res = verify_figure(path, r["provider"], r["model"], r["base_url"], r["api_key"])
    print(f"[verify] {res['verdict']}\n        image: {res['image']}")
    for name, ok, q, ans in res["checks"]:
        print(f"        [{'x' if ok else ' '}] Q: {q}  ->  answer={ans}")
    print(f"        description: {res['description']}")
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())