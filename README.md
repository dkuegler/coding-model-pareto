# coding-model-pareto

Generates a **Pareto frontier** image comparing LLMs on coding / software-engineering
benchmark performance against price. Benchmark scores are inverted to a *benchmark
error* (100 − score %), so **both** axes are minimized (lower is better), and all
models are annotated on the plot.

Data is scraped live from the web, stored as dated snapshot CSVs under a
per-user data directory (see [Data directory](#data-directory)), and
optionally assisted by — or verified by — a coding model via any
OpenAI-compatible endpoint.

## Features

- **Live scraping** of pluggable coding-benchmark sources and OpenRouter's model
  catalog (token pricing for hundreds of models). Collects several benchmarks at
  once; each source drops out gracefully if unreachable.
- **Fresh benchmark data**: the built-in sources span agentic terminal and
  repo-fixing benchmarks with per-task cost (Terminal-Bench 2.1 on tbench.ai,
  SWE-bench Verified on swebench.com, Aider Polyglot), plus the live
  **Artificial Analysis coding index** read from OpenRouter's catalog
  (`claude-opus-5`, `gpt-5.6-sol`, `grok-4.6`, …), refreshed every run.
  Additional score sources: **LiveCodeBench** classic (livecodebench.github.io,
  per-model mean pass@1) and **Pro** (user-supplied scores),
  **BenchLM** coding category (benchlm.ai), the **Arena.ai** Agent-Code
  (percentage) and Code/WebDev (Elo) leaderboards, and **llm-stats.com**
  (one catalog fetch feeds SWE-bench Verified, SWE-bench Pro, SciCode,
  Apex Agents, Coding Arena and the composite code index).
- **Dated tables**: every run stores `data/tables/YYYY-MM-DD_benchmarks.csv`,
  `data/tables/YYYY-MM-DD_pricing.csv` and `data/merged/YYYY-MM-DD_combined.csv`.
- **Pareto frontier** over (benchmark error ↓, price ↓) with all points labeled;
  rendered to `figures/…png` and `.svg` — one figure per collected benchmark with
  `--all-plots`.
- **Offline mode** via the seed snapshot bundled with the package (works on a
  fresh install, no network needed), and offline seed creation (`--make-seed`).
- **AI assistance** (optional) to fill missing token prices and write a frontier
  analysis, using any OpenAI-compatible endpoint (no hardcoded providers/models/keys).
- **Figure verification** (optional) by a multimodal model that checks the plot.

---

## Quick start

From PyPI:

```bash
pip install coding-model-pareto
pareto              # full live pipeline (scrape -> merge -> plot)
```

Or from a source checkout (uses uv; creates `.venv`):

```bash
# 1. install dependencies
uv sync

# 2. run the full live pipeline (scrape -> merge -> plot)
uv run python pareto.py

# 3. inspect the outputs (under the user data directory, see "Data directory")
ls ~/.local/share/coding-model-pareto/data/tables \
   ~/.local/share/coding-model-pareto/figures
```

That's it. The default run needs only an internet connection. Everything AI-related
is opt-in. All artifacts are written to the per-user *data directory* — never
into the installed package or, by default, the current working directory.

```bash
# offline / reproducible runs from the bundled seed snapshot
uv run python pareto.py --offline

# different price axis
uv run python pareto.py --metric price_out        # $/1M output tokens
uv run python pareto.py --metric price_blended    # blended in/out (default 10% in)

# plot a specific collected benchmark (e.g. the updated agentic ones)
uv run python pareto.py --plot-benchmark tbench_terminal_bench
uv run python pareto.py --plot-benchmark swebench_verified
uv run python pareto.py --benchmark tbench_terminal_bench --plot-benchmark tbench_terminal_bench

# render a Pareto figure for every collected benchmark
uv run python pareto.py --all-plots

# enable AI assistance (needs a provider/model, see "AI configuration")
uv run python pareto.py --ai --provider openai --model gpt-4o

# have a multimodal model verify the figure
uv run python pareto.py --verify-figure

# snapshot live data into data/seed for later offline use
uv run python pareto.py --make-seed

# run the test suite
uv run pytest tests/
```

---

## Example output (2026-08-24)

A run of `uv run python pareto.py --offline` produces dated files and this
terminal output:

```console
$ uv run python pareto.py --offline
[collect] offline mode: loading seed data
[data] coding-model-pareto/data/merged/2026-08-24_combined.csv (388 rows)
[fig] coding-model-pareto/figures/2026-08-24_pareto_polyglot-cost_per_task.png
[fig] frontier (8 models) on polyglot:
      - gpt-5 (high)
      - gpt-5 (medium)
      - gpt-5 (low)
      - DeepSeek-V3.2-Exp (Reasoner)
      - DeepSeek-V3.2-Exp (Chat)
      - Grok 3 Mini Beta (high)
      - DeepSeek Chat V3 (prev)
      - gpt-4o-mini-2024-07-18
```

Generated, dated artifacts (relative to the data root):

```
data/tables/2026-08-24_benchmarks.csv      # 388 rows: 69 polyglot + 122 AA + 17 TB2.1 + 180 SWE-bench Verified
data/tables/2026-08-24_pricing.csv         # ~460 pricing rows (OpenRouter)
data/merged/2026-08-24_combined.csv        # 388 joined rows
data/raw/2026-08-24/                       # raw scrape snapshots (online runs)
figures/2026-08-24_pareto_polyglot-cost_per_task.png            (and .svg)
figures/2026-08-24_pareto_aa_coding_index-price_out.png         (--plot-benchmark openrouter_aa)
figures/2026-08-24_pareto_terminal_bench_2_1-cost_per_task.png  (--plot-benchmark tbench_terminal_bench)
figures/2026-08-24_pareto_swebench_verified-cost_per_task.png   (--plot-benchmark swebench_verified)
figures/2026-08-24_pareto_llmstats_swebench_pro-price_out.png   (llm-stats.com sources; one per benchmark with --all-plots)
figures/2026-08-24_analysis.md             # AI analysis (with --ai)
```

First rows of the merged table:

```csv
model,provider,family,size_b,benchmark,score,price_in,price_out,price_blended,cost_per_task,source_bench,source_price
gpt-5 (high),openai,openai,,polyglot,88.0,1.25,10.0,9.125,0.12924444444444444,aider,openrouter
gpt-5 (medium),openai,openai,,polyglot,86.7,1.25,10.0,9.125,0.07862222222222223,aider,openrouter
o3-pro (high),openai,openai,,polyglot,84.9,20.0,80.0,74.0,0.6503111111111111,aider,openrouter
openai/gpt-5.6-sol,openai,openai,,aa_coding_index,77.4,2.0,10.0,9.2,,openrouter_aa,openrouter
```

Each benchmark is exploded into its own frontier: on the fresh
`--plot-benchmark openrouter_aa` (metric auto-switched to `price_out`),
`uv run python pareto.py --offline --plot-benchmark openrouter_aa` yields:

```
[fig] frontier (8 models) on aa_coding_index:
      - anthropic/claude-opus-5
      - openai/gpt-5.6-sol
      - x-ai/grok-4.6
      - google/gemini-3.7-flash
      - openai/gpt-5.6-luna
      - deepseek/deepseek-v4-flash-0731
      - deepseek/deepseek-v4-flash
      - inclusionai/ling-3.0-flash
```

---

## Pipeline / design

```
                      live web sources                     optional AI assist
   ┌────────────────────────────┐   ┌─────────────────────┐   ┌────────────────────┐
   │ benchmarks (pluggable)     │   │ pricing (OpenRouter)│  coding model (e.g.  │
   │ Aider Polyglot + AA index  │   │ 419 models w/ $/1M  │  Qwen3.8 or GPT-OSS, │
   └──────────────┬──────────────┘   └───────────┬─────────┘  multimodal variant  │
                  │ scrape                       │             │                  │
                  v                             v             └─────────┬──────────┘
          data/tables/YYYY-MM-DD_benchmarks.csv  data/tables/..._pricing.csv
                  │                             │        (fills missing prices,
                  └──────────────┬──────────────┘         writes analysis)
                                 v
                  data/merged/YYYY-MM-DD_combined.csv  (join on normalized model name)
                                 │
                                 v
              Pareto frontier computation  (benchmark error ↓, cost ↓)
                                 │
                                 v
                  figures/YYYY-MM-DD_pareto_<bench>-<metric>.{png,svg}
```

Key modules in `codingpareto/`:

| Module | Purpose |
| --- | --- |
| `collectors/base.py` | `BenchmarkSource` base class + row schema; subclass to add a source |
| `collectors/benchmarks.py` | benchmark registry: `AiderPolyglot` (pass rate + cost/task), `OpenRouterAA` (Artificial Analysis coding index via OpenRouter), `TBenchTerminalBench` (Terminal-Bench 2.1 from tbench.ai), `SWEBenchVerified` (SWE-bench Verified from swebench.com), `LiveCodeBench`/`LiveCodeBenchPro` (LiveCodeBench mean pass@1; Pro from a local JSON), `BenchLM` (benchlm.ai coding category), `ArenaAgentCode`/`ArenaCode` (Arena.ai agent-Code and Code/WebDev), `LlmStatsSweBenchVerified`/`LlmStatsSweBenchPro`/`LlmStatsSciCode`/`LlmStatsApexAgents`/`LlmStatsCodingArena`/`LlmStatsCodeIndex` (llm-stats.com leaderboards from the model catalog) |
| `collectors/pricing.py` | OpenRouter API scraper: per-model $/1M in/out token prices |
| `normalize.py` | canonical model-name / alias reconciliation for cross-source joins |
| `merge.py` | join benchmark × pricing rows, derive `price_blended` |
| `frontier.py` | nondominated-set computation (`Point` = error vs cost, both minimized) |
| `plot.py` | matplotlib scatter (all models annotated) + red frontier step-line |
| `ai.py` | OpenAI-compatible client for price estimation and written analysis |
| `vision.py` | multimodal verification of the rendered figure |
| `seed.py` | offline snapshot/restore so the pipeline runs without network |
| `config.py` | provider/model resolution: CLI → env/.env → opencode config → interactive |

---

## Data directory

All generated artifacts live under a per-user **data root**, independent of the
installed package and the current working directory:

| Platform | Default data root |
| --- | --- |
| Linux | `$XDG_DATA_HOME/coding-model-pareto` (usually `~/.local/share/coding-model-pareto`) |
| macOS | `~/Library/Application Support/coding-model-pareto` |
| Windows | `%LOCALAPPDATA%\coding-model-pareto` |

Override the root with the `CMP_DATA_DIR` environment variable. Layout inside
the root (paths below are relative to it):

| Path | Contents |
| --- | --- |
| `data/tables/YYYY-MM-DD_benchmarks.csv` | dated coding benchmark table |
| `data/tables/YYYY-MM-DD_pricing.csv` | dated pricing table (OpenRouter, plus AI estimates if enabled) |
| `data/merged/YYYY-MM-DD_combined.csv` | joined rows (12 columns, see below) |
| `data/seed/` | offline snapshot (`--offline`), written by `--make-seed` |
| `data/raw/` | reserved for raw scrape snapshots |
| `figures/` | `…_pareto_<bench>-<metric>.png/.svg`, plus `YYYY-MM-DD_analysis.md` |

Merged row columns: `model, provider, family, size_b, benchmark, score,
price_in, price_out, price_blended, cost_per_task, source_bench, source_price`.

---

## Command-line flags

Run `uv run python pareto.py --help` for the current list.

### Pipeline control

| Flag | Default | Description |
| --- | --- | --- |
| `--offline` | off | Use the seed snapshot instead of scraping the internet. |
| `--make-seed` | off | After collecting, write today's data into `data/seed/` for later offline use. |
| `--benchmark` | `aider_polyglot,openrouter_aa,tbench_terminal_bench,swebench_verified,livecodebench_classic,livecodebench_pro,benchlm,arena_agent_code,arena_code,llmstats_swebench_verified,llmstats_swebench_pro,llmstats_scicode,llmstats_apex_agents,llmstats_coding_arena,llmstats_index_code` | Comma-separated benchmark collectors to run. |
| `--plot-benchmark` | first of `--benchmark` | Which collected benchmark to plot / show on the frontier. |
| `--all-plots` | off | Render a Pareto figure for every collected benchmark (one per `benchmark` tag present in the merged rows). |
| `--n-tests` | `225` | Number of tasks in the benchmark run, used to derive cost/task (per-task benchmarks). |
| `--metric` | per-benchmark | Price axis: `cost_per_task`, `price_out`, or `price_blended` (defaults to `cost_per_task` for per-task benchmarks, `price_out` for token-index benchmarks). |
| `--in-frac` | `0.1` | Input-token fraction for the `price_blended` metric. |
| `--day` | today | Date tag (`YYYY-MM-DD`) used for CSV/figure names. |

### AI assistance

| Flag | Default | Description |
| --- | --- | --- |
| `--ai` | off | Enable AI assistance (price estimation + frontier analysis). |
| `--ai-mode` | `all` | `estimate`, `analysis`, or `all`. |
| `--provider` | — | AI provider name. |
| `--model` | — | AI model id; `provider/model` compound also accepted. |
| `--base-url` | — | Endpoint override (OpenAI-compatible base URL). |
| `--api-key` | — | Endpoint API key override. |
| `--no-interactive` | off | Do not prompt to select a model; fail if none is configured. |

### Figure verification

| Flag | Default | Description |
| --- | --- | --- |
| `--verify-figure` | off | Ask a multimodal model to verify the rendered figure. |
| `--verify-figure-path` | generated figure | Path of the figure to verify. |
| `--verify-provider` | `--provider` | Provider for verification (e.g. one hosting a multimodal model). |
| `--verify-model` | `CMP_AI_VERIFY_MODEL` | Multimodal model id for verification. |

---

## AI configuration (no hardcodes)

Providers, models and API keys are **never hardcoded**. They are resolved, in
priority order:

1. **Command line**: `--provider`, `--model`, `--base-url`, `--api-key`
   (and `--verify-provider` / `--verify-model` for verification).
2. **Environment / `.env` file** (copy `.env.example` → `.env`; see table below).
3. **Interactive picker** — when the model is still unspecified **and** stdin is a
   terminal: lists discovered providers, fetches and lists their models, and lets
   you pick. It suggests the opencode default model where available.
4. **Failure** — if the model is still unspecified and stdin is **not** a terminal
   (or `--no-interactive` is set), the command **fails** with a clear error instead
   of silently guessing.

### Environment variables

| Variable | Purpose |
| --- | --- |
| `CMP_AI_PROVIDER` | Active provider name for `--ai`. |
| `CMP_AI_MODEL` | Active model id for `--ai` (or `provider/model`). |
| `CMP_AI_BASE_URL` | OpenAI-compatible base URL override. |
| `CMP_AI_API_KEY` | API key override. |
| `CMP_AI_VERIFY_PROVIDER` | Provider for `--verify-figure`. |
| `CMP_AI_VERIFY_MODEL` | Multimodal model id for `--verify-figure`. |
| `CMP_<NAME>_BASE_URL` | Declare an additional provider named `<name>` (lowercased). |
| `CMP_<NAME>_API_KEY` | API key for that provider. |

### Provider discovery

- **`.env` / env vars**: `CMP_<NAME>_BASE_URL` registers provider `<name>`.
- **opencode config**: as a convenience, OpenAI-compatible entries from
  `~/.config/opencode/opencode.jsonc` (base URL + key) are auto-discovered as
  providers for use in the interactive picker.

AI calls use the OpenAI-compatible `POST /v1/chat/completions` interface (with
image support for verification), the same interface `opencode` talks to.

### Example `.env`

See `.env.example`; minimal:

```env
CMP_AI_PROVIDER=openai
CMP_AI_MODEL=gpt-4o
# CMP_AI_BASE_URL=https://api.openai.com/v1
# CMP_AI_API_KEY=sk-...
# CMP_AI_VERIFY_MODEL=gpt-4o   # multimodal model for --verify-figure
```

---

## AI integration tasks

Two assist tasks can be delegated to a coding model:

- **Price estimation** (`--ai-mode estimate`): models missing token pricing are
  sent to the model, which returns `Model<TAB>price` lines (reasoning disabled for
  deterministic output). Results are joined into the pricing table with
  `source = ai:<model>`, boosting `price_out` coverage.
- **Frontier analysis** (`--ai-mode analysis`): a short market commentary on the
  frontier models, saved to `figures/YYYY-MM-DD_analysis.md`.

Any OpenAI-compatible endpoint works (text models for both tasks).

## Figure verification via a multimodal model

`--verify-figure` sends the rendered PNG to a **multimodal** model, asking it to
confirm six properties: scatter chart, red Pareto frontier, color-grouped points,
log cost axis, benchmark-percentage y-axis, and per-model labels. Each check is
printed `[x]`/`[ ]` with a PASS/WARN verdict and the model's short description.
Text-only endpoints are rejected by the server with a 400.

```bash
uv run python pareto.py --offline --verify-figure \
    --verify-provider <provider> --verify-model <multimodal-model>
```

---

## Adding a new benchmark source

Benchmark sources are pluggable. To add one:

1. Subclass `BenchmarkSource` (`codingpareto/collectors/base.py`) and set
   `name`, `benchmark` (the row tag, e.g. `polyglot`) and `source_url`; implement
   `collect()`. Each row needs at least `model`, `benchmark`, `score` and
   `source`; set `cost_per_task`/`total_cost` when the source provides per-task
   cost (used by the `cost_per_task` price metric).
2. Register an instance in `BENCH_COLLECTORS` in
   `codingpareto/collectors/benchmarks.py` (or import your module there).
3. (Optional) add a human-readable label in `SOURCE_LABELS` in
   `codingpareto/plot.py` so the figure caption attributes the score source.

That's it: `--benchmark <name>` collects it, `--plot-benchmark <name>` plots its
frontier, and `--make-seed` snapshots it for offline runs. Example:

```python
# codingpareto/collectors/mybench.py
from ..net import get_json
from .base import BenchmarkSource

class MyBench(BenchmarkSource):
    name = "my_bench"
    benchmark = "my_index"
    source_url = "https://api.example.invalid/v1/leaderboard"

    def collect(self, n_tests: int | None = None, **kwargs) -> list[dict]:
        data = get_json(self.source_url)
        return [self.row(m["id"], m["score"]) for m in data]
```

## Disclaimer

This project was developed predominantly by an AI coding agent (Qwen3.8) with
human supervision. It is licensed under Apache-2.0 and provided **as-is**,
**without warranty of any kind**: the code, the scraped data, and the generated
figures are not guaranteed to be correct, complete, or bug-free, and the web
sources it scrapes can change or break at any time. Any conclusions you draw
from the Pareto frontiers are your own responsibility. Use at your own risk.

---

## Notes

- Benchmarks that report per-task cost (Aider Polyglot, Terminal-Bench 2.1,
  SWE-bench Verified) use the `cost_per_task` metric by default; benchmarks
  without per-task cost (Artificial Analysis coding index, LiveCodeBench,
  BenchLM, Arena.ai arenas, llm-stats.com scores) fall back to `price_out`.
  Override with `--metric`.
- The Pareto frontier minimizes **both** `cost` and `benchmark error`
  (100 − score %). Cheap/free models sit at the low-error* low-cost edge; a model
  is on the frontier only if nothing else is strictly better on one axis and not
  worse on the other.
- Data updates each run: repeated runs on the same day overwrite that day's tables,
  and a new date begins a fresh dated set.
- **LiveCodeBench Pro** has no official public leaderboard; drop a JSON object in the
  LiveCodeBench performances schema at `<data root>/data/livecodebench_pro.json` to
  supply scores
  (`{"performances":[{"model":"...","pass@1":...}]}`). It yields no rows when absent.
- Requirements: Python ≥ 3.11 (project deps: `beautifulsoup4`, `matplotlib`).
  Install with `pip install coding-model-pareto`, or from a checkout with `uv`.