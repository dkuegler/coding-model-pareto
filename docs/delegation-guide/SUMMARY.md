# Delegation Guide (Summary) — Which Model Class for Which Coding Work

Author: David Kügler <david.kuegler@dzne.de>

(c) 2026, licensed under Apache 2.0

For **humans and AIs** (orchestrators, subagent routers). Detailed rationale, full
benchmark tables and update procedures: [`FULL.md`](FULL.md), [`UPDATE.md`](UPDATE.md).

Data: snapshot **2026-08-27** of `coding-model-pareto` (14 public coding benchmarks + 
OpenRouter pricing). All scores/prices are as-of that date — re-check before acting on 
them (see update guide).

---

## 1. The four model classes (+ one property)

Each class names its **efficient picks (★, top 3)** — the members closest to the
Pareto front of performance vs task price (published cost-per-task preferred; the
mixed \$/1M price as proxy; ρ = price ÷ frontier price at ≥ its score, ρ 1.0 = on
the front). Default to #1; take the cheapest ★ when budget outranks score; the rest
cover overlays/ecosystems. **Open-weight / self-hosted is a property (O), not a
class** — it attaches to any class and is chosen by your **hardware (VRAM)**, not by
price; the last column lists each class's best open-weight members ranked by VRAM,
smallest first.

| Class | Role | Identify by (any model, any vendor) | Examples (2026-08) | Price band ($/1M out · mixed) | ★ Efficient picks (top 3, ρ) | Open-weight members (by VRAM ↑) |
|---|---|---|---|---|---|---|
| **C1 — Frontier** | Orchestrator-grade: architecture, hard bugs, multi-file refactors, security review, final arbitration | Top-10 on ≥2 independent coding leaderboards (AA coding index, llm-stats code index, SWE-bench Verified/Pro, Arena Code); SWE-bench Verified ≳ 85 | `claude-opus-5`, `claude-fable-5`, `claude-mythos-preview`, `gpt-5.6-sol`, `kimi-k3`, `grok-4.6`, `qwen3.8-max`, `glm-5.3` | 4–50 · mixed 4.1–46 | **`claude-fable-5`** (TB 83.8 @ \$1.24/task) · `claude-opus-5` (AA 78.0, mixed \$23) · `gpt-5.6-sol` (AA 77.4, mixed \$9.2) | — |
| **C2 — Workhorse** | Default implementer: features with clear spec, tests, routine refactors, first-pass review | SWE-bench Verified ≈ 78–85 or code index 30–45; ~1 class below frontier on arenas | `claude-sonnet-5`, `gpt-5.6-terra`, `deepseek-v4-pro-0813`, `gemini-3.1-pro-preview`, `kimi-k2.6`, `qwen3.7-max`, `glm-5.2` | 3–15 · mixed 3.1–11 | **`deepseek-v4-pro-0813`** (code 44.3, mixed \$3.14) · `gpt-5.6-terra` (code 46.3, mixed \$11) · `gemini-3.1-pro-preview` (TB 65.8 @ \$0.52/task) | `qwen3-235b-a22b` (~140 GB) · `deepseek-v4-pro` open (140–330 GB) |
| **C3 — Economy** | High-volume subagents: explore/search, boilerplate, docs, simple edits, test generation at scale, lint fixes | On the cost↔quality Pareto frontier; SWE-bench ≳ 75 **at** ≤ $2/M out | `glm-5.3-flash`, `deepseek-v4-flash-0731`, `gemini-3.7-flash`, `minimax-m3`, `gpt-5.6-luna`, `hy3`, `mimo-v2.5-pro`, `qwen3.8-27b`, `step-3.5-flash` | 0.1–5 · mixed 0.1–4.6 | **`gemini-3.7-flash`** (AA 76.1, mixed \$1.73) · `glm-5.3-flash` (AA 71.5, mixed \$0.23) · `deepseek-v4-flash-0731` (AA 69.1, mixed \$0.11) | `qwen3.8-27b` (~16 GB, 24 GB card) · `qwen3.6-27b` (~16 GB) · `qwen3.5-397b-a17b` (140+ GB) |
| **C5 — Draft / tiny** | Commit messages, rename/format passes, classification/routing, autocomplete-style completions | ≤ ~30B params or price_out ≤ $0.5; *not* trusted for logic | `ling-3.0-flash`, `laguna-xs-2.1`, `solar-pro4`, `gpt-oss-20b`, `gpt-oss-120b`, `gemini-3.1-flash-lite`, `mistral-small-24b`, `devstral-2` | ≤ 0.5 · mixed 0.06–1.4 | **`solar-pro4`** (AA 52.7, mixed \$0.11) · `ling-3.0-flash` (AA 50.6, mixed \$0.06) · `laguna-xs-2.1` (SWE-V 70.9, mixed \$0.11) | `gpt-oss-20b` (~13 GB) · `mistral-small-24b` (~14 GB) · `gpt-oss-120b` (~70 GB) |

*★ = efficient picks, ranked by proximity ρ to the performance↔task-price Pareto
front (full guide §3 intro); default to the #1. Open-weight column: VRAM is an
estimate from parameter counts (Q4 ≈ 0.6–0.7 GB/1B); class comes from benchmarks,
hardware from params. Self-host details: full guide §4.4.*

**Specialization overlays** (combine with a class): **R** = adjustable reasoning effort
(`high`/`max` variants; needed for algorithm design, subtle bugs); **V** = multimodal/vision
(UI screenshots, diagram → code, figure verification); **L** = long context ≥ 1M tokens
(whole-repo ingestion: `deepseek-v4-flash-0731` (1.3M), `glm-5.3-flash` (1.3M),
`gpt-5.6-*` (1.05M), `gemini-3.7-flash`, `qwen3.8-*`, `claude-*-5` — all 1M+).

## 2. Task → class routing

| Task | Class (+overlay) | Reasoning effort |
|---|---|---|
| System design, architecture decisions, threat models | **C1** | high |
| Heisenbugs, concurrency/perf debugging, "why is this failing" | **C1 + R** | high |
| Multi-file refactor without a complete spec | **C1** (plan) → **C2** (execute per-file) | medium→low |
| Feature implementation from a clear spec/ticket | **C2** | medium |
| Writing unit tests, fixtures, docs, boilerplate | **C3** | low |
| Codebase exploration / "find where X happens" (fan-out) | **C3** swarm | none–low |
| First-pass PR review | **C2**; escalate findings to **C1** | medium |
| Security-sensitive final review | **C1 + R** | high |
| UI/screenshot-driven fixes, figure checks | **C2/C3 + V** | low |
| Whole-repo questions (>200k ctx) | **C2/C3 + L** | low–medium |
| Commit messages, formatting, routing, tagging | **C5** | none |
| Secrets/ITAR/air-gapped code | **any class + O** (self-host by VRAM) | per task |
| Competitive-programming-style algorithm tasks | **C1 + R** (or o4-mini-class specialist) | high |

**Orchestration pattern:** one **C1** planner/reviewer + N **C2** implementers + N **C3**
scouts. Never fan out C1 — it is 10–100× the unit cost of C3 with no benefit on
retrieval-style work. When a task has no overlay/ecosystem constraint, use the #1 ★
pick (or the cheapest ★ when budget outranks score).

## 3. Reasoning effort (the hidden cost dial)

Measured on Aider Polyglot (`gpt-5`): low 81.3 / $0.046 → medium 86.7 / $0.079 → high
88.0 / $0.129 per task — **+6.7 points for 2.8× the cost**. Arena leaderboards show the
same pattern (`*-high` ≫ base). Rules:

1. **Match effort to uncertainty**, not to importance of the topic: a critical but
   well-specified change runs fine at medium.
2. High effort only where the search space is the problem (design, debugging, novel
   algorithms). It mostly buys *more tokens*, so it multiplies bill exactly like a
   bigger model.
3. Never spend high effort on retrieval, renames, boilerplate, or docs.
4. When stuck in a loop, escalate **model class** before escalating effort — a C1 at
   medium beats a C3 at max for hard problems, usually at lower total cost.

## 4. Price-efficiency: think cost per *task*, not per token

Total task cost = `(tokens_in × price_in + tokens_out × price_out) / 1e6`, and **token
counts vary 10–100× between models and harnesses** for the same task. Measured
(Terminal-Bench 2.1): `fable-5` [Claude Code] 83.8% @ \$1.24/task vs `gpt-5.5`
[Codex] 83.2\% @ \$4.63/task — the *cheaper-per-token* model costs ~4× more per
solved task because it burns more tokens; the same `gpt-5.5` costs \$1.11 under a
different harness (Terminus 2). SWE-bench: `minimax-m2.5` 75.8% @ \$0.073/task vs
`claude-4.5-opus` 74.4% @ \$0.72/task.

1. Compare models on **cost per solved task** where available (SWE-bench,
   Terminal-Bench, Polyglot publish it); use \$/1M only as a proxy.
2. Weak-but-cheap loses when retries/loops multiply tokens: require ≥ ~70% first-pass
   capability for the task type before considering a C3 model.
3. The **harness** (agent scaffold) moves cost as much as the model — pin it when
   comparing.
4. Batch/priority variants differ ~2× in price; use batch for CI-scale jobs.

## 5. Quick identification checklist (new model, 5 minutes)

1. Score ≥ class threshold on ≥ 2 of: SWE-bench Verified, AA coding index, llm-stats
   code index, Arena Code (see full guide §3 for thresholds).
2. Price band consistent with the class ($/1M out, mixed $/1M, **and** published
   cost/task).
3. Context window fits the task class (≥ 1M for repo-scale work).
4. Reliable tool-calling / structured output (check provider docs; arenas are a proxy).
5. Close to the Pareto front of performance vs task price — the ★ picks are each
   class's top-3 by front proximity ρ (full guide §3 intro); if strictly dominated,
   pick the dominator instead.
6. Self-hosting in scope? Check weights + license, then size VRAM from parameters
   (Q4 ≈ 0.6–0.7 GB/1B) rather than from token price.

---
*Sources: see FULL.md §8. Generated 2026-08-27 from the
2026-08-27 dataset; refresh quarterly or on major releases (UPDATE.md).*