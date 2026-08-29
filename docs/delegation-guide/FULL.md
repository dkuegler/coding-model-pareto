# Full Delegation Guide — Model Classes for Coding Work

Author: David Kügler <david.kuegler@dzne.de>

(c) 2026, licensed under Apache 2.0

Audience: **humans** choosing a subscription/API model and **AI orchestrators** (e.g.
opencode) routing subtasks to subagents. This guide teaches *classes* of models, how to
recognize whether any given model — including ones released after this writing —
belongs to a class, and which class to delegate which work to. It also flags the
**efficient picks (top 3, ranked by proximity to the performance↔task-price Pareto
front)** in each class and treats open-weight /
self-hosted as a *property* you choose by hardware, not a separate rank.

Companion documents: [`SUMMARY.md`](SUMMARY.md) (quick reference) and 
[`UPDATE.md`](UPDATE.md) (refresh procedure).

> **Data basis:** all benchmark scores and prices below come from the 2026-08-27
> snapshot of `coding-model-pareto` (`data/merged/2026-08-27_combined.csv`,
> 1231 rows over 14 benchmarks + OpenRouter pricing). Sources and caveats: §8–§9.
> Models ship weekly — treat numbers as dated and re-verify with the update guide.
> Token prices are shown as \$/1M out **and** \$/1M mixed — the dataset's
> `price_blended` (10% input + 90% output tokens, `--in-frac 0.1`).
> VRAM figures are estimates from parameter counts (§4.4), not from the dataset.

---

## 1. Why classes, not models

The market refreshes monthly; a guide that names "the best model" is stale on arrival.
What is stable is the **shape** of the market:

- a handful of *frontier* models that trade blows for #1,
- a dense *workhorse* band 5–15% behind them at half the price,
- an *economy* band that is 80–90% as good for 5–10% of the price,
- *tiny/draft* models for near-free mechanical work,
- plus orthogonal *overlays*: reasoning effort, vision, long context — **and
  open-weight/self-hostable as a property that can attach to any class**, chosen by
  the hardware you own rather than by a quality rank.

If you can classify a model, you can route work to it without caring whether it was
released yesterday. In every class below we name the current **efficient picks
(top 3)** — the members closest to the Pareto front of performance vs task price
(§3 intro defines the ranking) — so you can default to #1 without re-deriving the
frontier yourself.

## 2. The benchmark lenses used here (and what each actually measures)

| Lens | Measures | Cost data? |
|---|---|---|
| SWE-bench Verified (`swebench.com`, `llm-stats.com`) | Autonomous real GitHub issue fixing | per-task \$ for some entries |
| SWE-bench Pro (llm-stats) | Harder, contamination-screened repo fixing | no |
| Terminal-Bench 2.1 (`tbench.ai`) | Agentic terminal/sysadmin tasks | per-task \$ |
| Aider Polyglot (`aider.chat`) | Multi-language code editing, with reasoning-effort variants | per-task \$ |
| Artificial Analysis coding index (via OpenRouter catalog) | Composite coding index, fresh | no (token prices) |
| llm-stats code index | Composite of coding benchmarks | no |
| Arena Code / WebDev + Agent-Code (`arena.ai`) | Human preference (Elo / %) on real coding prompts | no |
| LiveCodeBench | Competitive programming / algorithms | no |
| BenchLM coding | Coding QA composite | no |
| SciCode (llm-stats) | Scientific computing | no |

**No single benchmark is sufficient.** Contamination, harness effects (§6.3) and
preference-vs-correctness gaps mean a model qualifies for a class only via §3's
*two-independent-sources* rule.

## 3. Class taxonomy and identification criteria

> **Efficient picks (top 3)** in each class = the three members closest to the Pareto
> front of the **performance↔task-price** plane. Proximity ρ = price ÷ lowest frontier
> price at ≥ the model's score (ρ 1.0 = on the front), computed per plane: published
> cost-per-task (Terminal-Bench 2.1, SWE-bench harnesses, Polyglot) preferred over the
> mixed \$/1M token proxy (`price_blended`). Ties: per-task basis first, then higher
> score. Default to the #1 ★; take the cheapest ★ when budget outranks score.

### C1 — Frontier (orchestrator-grade)

**Identification (need A + B):**
- A: top-10 on ≥ 2 of {AA coding index, llm-stats code index, Arena Code, SWE-bench
  Verified/Pro}, or SWE-bench Verified ≳ 85.
- B: best-in-family (vendor's current flagship tier).

**Members (2026-08):** `claude-opus-5` (AA 78.0, mixed \$23.0), `claude-fable-5` (SWE-V 95.0,
SWE-Pro 80.0 — Anthropic's ultra tier at \$50/M out, mixed \$46.0), `claude-mythos-preview`
(SWE-V 93.9, code index 46.7 — near-frontier, **pricing unverified**, watch for its
API), `gpt-5.6-sol` (code index 50.6, AA 77.4, mixed \$9.2), `kimi-k3` (AA 76.2, apex-agents 37.6,
Arena-Agent #4, mixed \$13.8), `grok-4.6` (apex-agents 57.5, AA 76.8, mixed \$5.6), plus near-frontier
`qwen3.8-max` (Arena Code #3, SWE-Pro 67.7, mixed \$5.6) and `glm-5.3` (AA 74.8, mixed \$4.1).

> **Efficient picks (top 3, ρ):** 1. `claude-fable-5` — Terminal-Bench 83.8 @
> **\$1.24/task** (ρ 1.0, per-task basis); 2. `claude-opus-5` — AA 78.0 @ mixed \$23.0
> (ρ 1.0); 3. `gpt-5.6-sol` — AA 77.4 @ mixed \$9.2 (ρ 1.0). Also on the AA mixed front:
> `grok-4.6` (76.8 @ mixed \$5.6) and `glm-5.3` (74.8 @ mixed \$4.1) — take grok-4.6 when
> budget outranks score (~¼ of Opus-5's token price).

**Use for:** architecture, ambiguous multi-file refactors, hard debugging, security
review, orchestrating/reviewing cheaper models' output.

### C2 — Workhorse (default implementer)

**Identification:** SWE-bench Verified 78–85 (or SWE-Pro 55–67, or code index 30–45);
mid-tier of a vendor's lineup; price_out roughly \$3–15/M.

**Members:** `claude-sonnet-5` (SWE-V 85.2 @ \$10, mixed \$9.2 — cheapest model ≥85), `gpt-5.6-terra`
(mixed \$11.0), `deepseek-v4-pro-0813` (code index 44.3 @ \$3.37, mixed \$3.14), `gemini-3.1-pro-preview`
(SWE-V 80.6 — best scientific, mixed \$11.0), `kimi-k2.6` (SWE-V 80.2 @ \$4, mixed \$3.70), `glm-5.2`
(mixed \$3.49), `qwen3.7-max` (SWE-V 80.4 @ \$4.42, mixed \$4.13), `gpt-5.5` (previous flagship, now mid-priced at
\$30, mixed \$27.5 — dominated, avoid).

> **Efficient picks (top 3, ρ):** 1. `deepseek-v4-pro-0813` — code index 44.3 @ mixed
> **\$3.14** (ρ 1.0); 2. `gpt-5.6-terra` — code index 46.3 @ mixed \$11.0 (ρ 1.2); 3.
> `gemini-3.1-pro-preview` — Terminal-Bench 65.8 @ **\$0.52/task** (ρ 1.7, per-task
> basis). 4th: `claude-sonnet-5` (TB 74.6 @ \$0.65/task, ρ 2.2) — the only member past
> the SWE-V 85 floor.

**Use for:** feature implementation against a spec, test writing, routine refactors,
first-pass code review.

### C3 — Economy (high-volume subagents)

**Identification:** Pareto-optimal on cost-vs-quality; price_out ≤ \$2/M; still
SWE-bench Verified ≳ 75 or AA ≳ 55 (below that, retries eat the savings — §6).

**Members:** `deepseek-v4-flash-0731` (AA 69.1, coding-arena #2 overall at
**\$0.12/M**, mixed \$0.11 — the standout utility model), `glm-5.3-flash` (AA 71.5, Arena Code
1634.3 at **\$0.25/M**, mixed \$0.23 — **new**, the standout value model), `gemini-3.7-flash`
(AA 76.1 @ \$1.88, mixed \$1.73 — frontier-class AA at economy price; 1M ctx), `minimax-m3`
(SWE-V 80.5 @ **\$1.20**, mixed \$1.11 — flagship-grade score at economy price), `gpt-5.6-luna`
(SWE-Pro 62.7 @ \$1.20, mixed \$1.10), `hy3` (SWE-V 78.0 @ \$0.53, mixed \$0.49 — **new**), `mimo-v2.5-pro`
(SWE-V 78.9 @ \$0.87, mixed \$0.83 — **new**), `qwen3.8-27b` (Arena Code #9 Elo 1594.8,
SWE-Pro 61.7 @ \$2.55, mixed \$2.34), `step-3.5-flash` (SWE-V 74.4 @ \$0.30, mixed \$0.28 — **new**),
`gemini-3.6-flash`, `claude-haiku-4.5` (SWE-V 73.3 @ \$5, mixed \$4.60 — weakest value here,
prefer for Claude-ecosystem tooling).

> **Efficient picks (top 3, ρ):** 1. `gemini-3.7-flash` — AA 76.1 @ mixed \$1.73
> (ρ 1.0, frontier-class AA at economy price); 2. `glm-5.3-flash` — AA 71.5 @ mixed
> \$0.23 (ρ 1.0, best raw value); 3. `deepseek-v4-flash-0731` — AA 69.1 @ mixed \$0.11
> (ρ 1.0, 1.3M ctx, max throughput per dollar). 4th: `gpt-5.6-luna` (code idx 39.9 @
> mixed \$1.10, ρ 1.0; TB 75.7 @ \$0.54/task). `minimax-m3` stays the near-flagship
> correctness pick (SWE-V 80.5) but sits farther off-front on price (ρ ~10).

**Use for:** exploration/search fan-out, boilerplate, docs, simple isolated edits,
test generation at scale, lint/format fixes, summarization of logs/diffs.

### Property O — Open-weight / self-hostable (not a class)

Open weights are an **orthogonal property**, not a quality rank. A model earns its
class (C1–C5) from benchmark scores regardless of openness; openness only decides
*where you can run it*. Any class member may also be self-hosted, and a model may
appear in both the cloud and self-host listings (§4.4). In the summary guide the
class table therefore carries open weights as a **column** ranked by VRAM, never as
a row of its own.

**Identification:** downloadable weights + license permitting commercial use; runs on
vLLM/SGLang/Ollama. Cloud API price ≈ negligible or self-funded GPU.

**Members by class** (from the 08-27 data; cloud mixed \$/1M in each entry — the
self-host decision itself is made by VRAM, see §4.4, cheapest self-host coder in bold):

| Class | Self-host candidates |
|---|---|
| C2 | `qwen3-235b-a22b` (LCB 80.4 — algorithm specialist, overlay R; mixed \$1.68), `deepseek-v4-pro` open release (mixed \$1.65) |
| C3 | **`qwen3.8-27b`** (AA 68.1, SWE-Pro 61.7; mixed \$2.34), `qwen3.6-27b` (SWE-V 77.2; mixed \$3.30), `qwen3.5-397b-a17b` (SWE-V 76.4; mixed \$2.15), `deepseek-v4-flash` open release (mixed \$0.15) |
| C5 | `gpt-oss-120b` (mixed \$0.16), `gpt-oss-20b` (mixed \$0.12), `nemotron-3-super-120b` (SWE-V 53.7; mixed \$0.37), `nemotron-3-ultra-550b` (SWE-V 70.7 — fails the C3 floor; mixed \$3.30), `mistral-small-24b` (mixed \$0.08), `devstral-2` |

**Choose by hardware (VRAM), not price/token** — see §4.4. Expect 1–2 classes below
frontier per dollar; win on privacy, control and marginal cost.

**Use for:** air-gapped/regulated code, high-volume CI batch jobs, fine-tuning on
proprietary code, deterministic offline pipelines.

### C5 — Draft / tiny

**Identification:** ≤ ~30B params or price_out ≤ \$0.5/M; not trusted for logic.

**Members:** `gpt-oss-20b` (mixed \$0.12), `gpt-oss-120b` (mixed \$0.16), `gemini-3.1-flash-lite` (\$0.25/\$1.5,
mixed \$1.38), `ling-3.0-flash` (\$0.021/\$0.063, mixed \$0.06 — cheapest model on the AA frontier, AA 50.6),
`laguna-xs-2.1` (SWE-V 70.9 @ \$0.12, mixed \$0.11 — shockingly capable, still verify),
`solar-pro4` (mixed \$0.11), `mistral-small-24b` (mixed \$0.08), `devstral-2`, `step-3.5-flash` (also C3),
`gpt-4o-mini` (legacy baseline — polyglot 3.6 shows how far the floor has moved).

> **Efficient picks (top 3, ρ):** 1. `solar-pro4` — AA 52.7 @ mixed \$0.11 (ρ 1.0);
> 2. `ling-3.0-flash` — AA 50.6 @ mixed \$0.06 (ρ 1.0, cheapest point on the AA front);
> 3. `laguna-xs-2.1` — SWE-V 70.9 @ \$0.12 (code-idx ρ 1.03) — prefer it when the task is
> actual code. `gpt-oss-20b`/`gpt-oss-120b` sit farther off-front (ρ 2.0–2.2).

**Use for:** commit messages, renames, formatting, routing/classification, draft
completions a stronger model will review.

### Overlays (orthogonal to class)

| Overlay | Meaning | Members / notes |
|---|---|---|
| **R — Reasoning effort** | `low/med/high/max` knob; more thinking tokens | `gpt-5.x (low…xhigh)`, `claude-* (high/max)`, `o3`/`o4-mini`, `deepseek-* (reasoner)`, `grok-*-high`. See §5. |
| **V — Vision** | Images in: UI screenshots, diagrams, figure checks | All Claude/GPT/Gemini flagships; `deepseek-v4-flash-vision-exp`; Qwen VL line. |
| **L — Long context** | ≥ ~1M tokens usable | `deepseek-v4-flash-0731` (1.3M), `glm-5.3-flash` (1.3M), `gpt-5.6-*` (1.05M), `gemini-3.7-flash`, `qwen3.8-*`, `claude-*-5`, `minimax-m3` (1M). |

## 4. Reference tables (2026-08-27)

> ★ = **efficient picks** — the class's top-3 by proximity ρ to the
> performance↔task-price front (§3 intro). Default to the #1 ★; take the cheapest ★
> when budget outranks score; others cover overlays/ecosystems.

### 4.1 Frontier & near-frontier

| Model | AA idx | code idx | SWE-V | SWE-Pro | Arena Code (Elo) | \$/1M out / mixed | ctx |
|---|---|---|---|---|---|---|---|
| claude-opus-5 ★ | **78.0** | 42.8 | — | — | 1690.6 (max) | 25 / 23.0 | 1M |
| claude-fable-5 ★ | 76.5 | 48.7 | **95.0** | **80.0** | 1626.3 | 50 / 46.0 | 1M |
| claude-mythos-preview | — | 46.7 | 93.9 | 77.8 | — | n/a | n/a |
| gpt-5.6-sol ★ | 77.4 | **50.6** | — | 64.6 | 1618.7 (xhigh) | 10 / 9.2 | 1.05M |
| kimi-k3 | 76.2 | 45.8 | — | — | 1673.7 (max) | 15 / 13.8 | 1M |
| grok-4.6 | 76.8 | 39.9 | — | — | 1628.8 (high) | **6** / 5.6 | 500k |
| qwen3.8-max | 71.8 | 42.0 | — | 67.7 | 1668.9 | 6 / 5.6 | 1M |
| glm-5.3 | 74.8 | 45.4 | — | — | 1598.6 (max) | 4.40 / 4.10 | 1M |

### 4.2 Workhorse

| Model | AA idx | code idx | SWE-V | SWE-Pro | \$/1M out / mixed |
|---|---|---|---|---|---|
| claude-sonnet-5 | 71.5 | 39.8 | 85.2 | 63.2 | 10 / 9.2 |
| gpt-5.6-terra ★ | 76.7 | 46.3 | — | 63.4 | 12 / 11.0 |
| deepseek-v4-pro-0813 ★ | 68.8 | 44.3 | (max: 80.6) | (max: 55.4) | **3.37** / **3.14** |
| gemini-3.1-pro-preview ★ | 68.8 | 32.9 | 80.6 | 54.2 | 12 / 11.0 |
| kimi-k2.6 | 61.8 | 35.4 | 80.2 | 58.6 | 4 / 3.70 |
| qwen3.7-max | 66.0 | 38.2 | 80.4 | 60.6 | 4.42 / 4.13 |
| glm-5.2 | 68.8 | 38.1 | (77.8 glm-5) | 62.1 | 3.74 / 3.49 |
| gpt-5.5 (avoid) | 74.9 | 41.1 | — | 58.6 | 30 / 27.5 |

### 4.3 Economy (Pareto standouts)

| Model | Best scores | \$/1M out / mixed | Note |
|---|---|---|---|
| deepseek-v4-flash-0731 ★ | AA 69.1, coding-arena **24.1 (#2)** | **0.12** / **0.11** | 1.3M ctx; ~210× cheaper per token than Opus 5 |
| glm-5.3-flash ★ | AA **71.5**, Arena Code **1634.3** | **0.25** / **0.23** | **best raw value**; AA frontier point; 1.3M ctx |
| gemini-3.7-flash ★ | AA **76.1** | 1.88 / 1.73 | frontier-class AA, 1M ctx; C3 pick #1 |
| minimax-m3 | SWE-V **80.5**, SWE-Pro 59.0 | 1.20 / 1.11 | SWE-V within 4.7 pts of Sonnet 5 |
| gpt-5.6-luna | SWE-Pro 62.7, code idx 39.9 | 1.20 / 1.10 | code-idx front point (ρ 1.0); OpenAI's lite tier |
| hy3 | SWE-V 78.0 | 0.528 / 0.49 | on the SWE-V frontier |
| mimo-v2.5-pro | SWE-V 78.9 | 0.87 / 0.83 | near-frontier SWE-V |
| qwen3.8-27b | Arena Code **#9** (1594.8), SWE-Pro 61.7 | 2.55 / 2.34 | also open-weight (property O) |
| step-3.5-flash | SWE-V 74.4 | 0.30 / 0.28 | cheap SWE workhorse |
| gemini-3.6-flash | SWE-Pro 58.7 | 3.75 / 3.45 | superseded by 3.7-flash |
| claude-haiku-4.5 | SWE-V 73.3, AA 43.9 | 5.00 / 4.60 | weakest value; ecosystem pick |
| ling-3.0-flash | AA 50.6 | 0.063 / 0.06 | cheapest on AA frontier (class C5 ★) |

### 4.4 Self-hosted (property O) — choose by hardware, not price

VRAM rule of thumb: **Q4 ≈ 0.6–0.7 GB per 1B total parameters** (+ ~10–20% for KV
cache/framework); FP16 ≈ 2 GB/1B. For MoE, memory follows **total** params, not
active. Sizes below are model-card parameter counts (the dataset has no VRAM data);
verify with your own runtime before buying hardware.

| Hardware tier | VRAM | Recommended (class) | Q4 est. |
|---|---|---|---|
| Consumer GPU | 8–16 GB | `gpt-oss-20b` (C5, 20B/3.6B), `mistral-small-24b` (C5, 24B) | ~13–14 GB |
| Prosumer GPU | 24 GB | **`qwen3.8-27b` (C3, 27B)** ← best self-hostable coder; `qwen3.6-27b` (C3, 27B) | ~16 GB |
| Workstation | 1–2× 48–80 GB | `gpt-oss-120b` (C5, 120B/5B), `qwen3.5-122b-a10b` (C5, 122B/10B — SWE-V 72.0, fails C3 floor), `nemotron-3-super-120b` (C5, 120B/12B) | ~70–75 GB |
| Server | multi-GPU ≥ 140 GB | `qwen3-235b-a22b` (C2, 235B/22B), `qwen3.5-397b-a17b` (C3, 397B/17B), `nemotron-3-ultra-550b` (C5, 550B/55B), `deepseek-v4-flash`/`pro` open (C3/C2, MoE) | ~140–330 GB |

Takeaway: `qwen3.8-27b` reproduces C3 economy quality on a single 24 GB card — the
one to buy for air-gapped work. The 120B+ MoE line needs a workstation/server but
moves you up a class.

### 4.5 Draft / tiny (C5)

| Model | Scores | \$/1M out / mixed | Note |
|---|---|---|---|
| solar-pro4 ★ | AA 52.7, SWE-V 70.6 | 0.12 / 0.11 | C5 pick #1 (AA front, ρ 1.0) |
| ling-3.0-flash ★ | AA 50.6 | 0.063 / 0.06 | cheapest on AA frontier |
| laguna-xs-2.1 ★ | SWE-V 70.9, SWE-Pro 47.6 | 0.12 / 0.11 | shockingly capable — verify |
| step-3.5-flash | SWE-V 74.4 | 0.30 / 0.28 | also C3 |
| gpt-oss-120b | AA 30.4, polyglot 41.8 (high) | 0.17 / 0.16 | OSS-friendly; below C3 on hard tasks |
| gpt-oss-20b | AA 20.7 | 0.13 / 0.12 | edge/draft |
| gemini-3.1-flash-lite | AA 34.7 | 1.50 / 1.38 | 1M ctx |
| mistral-small-24b | code idx 4.8 | 0.08 / 0.08 | |
| devstral-2 | arena 1193.5 | — | Mistral agentic specialist, weak on arenas |

### 4.6 Reasoning specialists (overlay R)

`o4-mini (high)` LiveCodeBench **87.3** @ \$4.40 (mixed \$4.07) — the algorithm/CP king per dollar;
`o3 (high)` 84.7 @ \$8 (mixed \$7.4); `deepseek-r1-0528` 84.4 @ \$2.15 (mixed \$1.99); `qwen3-235b-a22b` 80.4 @
\$1.82 (mixed \$1.68, self-hostable). On Polyglot, `gpt-5 (high)` 88.0 leads; `deepseek-v3.2-exp
(reasoner)` 74.2 @ **\$0.006/task** is the budget reasoner.

## 5. Reasoning levels — guidance

### 5.1 What effort buys (measured)

Aider Polyglot, same model, only effort changed:

| Setting | Score | \$/task |
|---|---|---|
| gpt-5 low | 81.3 | 0.046 |
| gpt-5 medium | 86.7 | 0.079 |
| gpt-5 high | 88.0 | 0.129 |
| claude-opus-4 no-think → 32k-think | 70.7 → 72.0 | — |
| claude-sonnet-4 no-think → 32k | 56.4 → 61.3 | — |

Arena leaderboards confirm within-family gains from effort: `gpt-5.5`
1457.5 → 1486.2 (high) → 1508.4 (xhigh); `claude-opus-4-8` 1539.1 → 1563.5 (high);
`gemini-3.5-flash` 1489.7 (med) → 1498.6 (high).

### 5.2 Rules

1. **none–low:** retrieval, renames, boilerplate, docs, summaries, routing.
2. **medium:** well-specified features, tests, ordinary bug fixes, review passes.
3. **high/max:** architecture, debugging where the search space is the problem,
   algorithm design, security analysis, "the tests pass but the behavior is wrong".
4. Effort multiplies output tokens → it is a **cost multiplier** identical to a
   pricier model. Treat `C3@high` vs `C1@medium` as an explicit trade-off; for hard
   problems the higher class at medium usually wins on both quality and total cost.
5. Non-reasoning models (or `effort=none`) have far lower, more predictable latency —
   prefer them in interactive loops and fan-out swarms.
6. Some families expose only discrete tiers (e.g. Claude `high`/`max` on arenas);
   treat `max` as "high + larger thinking budget", not a different model.

## 6. Price-efficiency: total cost per task

### 6.1 The formula

```
cost_task = (tokens_in × price_in + tokens_out × price_out) / 1e6   [+ retries × …]
```

The \$/1M **mixed** figures used throughout this guide are a fixed-ratio proxy for
this: `mixed = 0.1 × price_in + 0.9 × price_out` (the dataset's `price_blended`,
`--in-frac 0.1`). Real token ratios vary per workload; per-task costs (§6.2) beat
the proxy whenever they exist.

Both factors move: price per token **and** tokens consumed. Token counts vary
10–100× across models and harnesses for identical tasks.

### 6.2 Measured examples (2026-08-27)

Terminal-Bench 2.1 (score %, \$/task):
- `fable-5` [Claude Code] 83.8 @ **\$1.24** vs `gpt-5.5` [Codex] 83.2 @ **\$4.63** —
  the \$30/M model costs 3.7× more per solved task than the \$50/M model.
- Same model, different harness: `gpt-5.5` \$4.63 [Codex] vs \$1.11 [Terminus 2].
- `grok-4.5` [Cursor CLI] 79.3 @ **\$0.30** — best value at the top end; `gpt-5.6-terra`
  [Codex] 78.4 @ \$0.95; `gpt-5.6-luna` [Codex] 75.7 @ \$0.54.

SWE-bench Verified (mini-SWE-agent harness):
- `minimax-m2.5 (high)` 75.8 @ **\$0.073** vs `claude-4.5-opus (high)` 74.4 @ \$0.72 —
  1 point for 10× the money.
- `deepseek-v3.2` 70.0 @ \$0.448 — when "good enough" is actually enough.

Polyglot: `deepseek-v3.2-exp (reasoner)` 74.2 @ **\$0.006**/task.

### 6.3 Rules

1. Prefer benchmarks publishing **cost per task** (SWE-bench, Terminal-Bench,
   Polyglot). Use \$/1M tokens only when no per-task data exists.
2. **Pin the harness** when comparing; a model+harness pair is the real unit.
   Switching scaffold can change cost 4× at equal quality.
3. Beware the cheap-model trap: below ~70% task capability, retries and supervisor
   loops invert the savings. For delegation, require the cheap model to clear the
   task class's floor (see §3 C3 criterion).
4. Reasoning effort multiplies output tokens (§5) — include it in the cost estimate.
5. `:batch`/off-peak variants are ~50% off on several providers (observed for
   `gpt-5.6-*`, `claude-*-5`); use them for CI-scale, non-interactive work.
6. Cache-friendly prompting (stable prefixes) reduces `tokens_in × price_in`, which
   dominates for long-context review jobs.

## 7. Orchestration patterns (for AI routers)

Recommended default pipeline:

```
plan/review:  C1 (effort high)          — architecture, arbitration, security
implement:    C2 (effort medium)        — per-file/per-module execution
explore/etc:  C3 swarm (effort none-low)— search, read, summarize, boilerplate
mechanical:   C5                        — commit msgs, formatting, routing
self-host:    property O, by VRAM       — air-gapped / regulated / CI batch
```

Machine-readable routing table (for agent configs). The `efficient:` key is the
class's #1 ★ efficient pick (§3) — the default when no overlay/ecosystem
constraint applies:

```yaml
delegation:
  planning:        {class: C1, effort: high,   examples: [claude-opus-5, gpt-5.6-sol, grok-4.6], efficient: claude-fable-5}
  debugging_hard:  {class: C1, effort: high,   examples: [claude-opus-5, gpt-5.6-sol], efficient: claude-fable-5}
  implement:       {class: C2, effort: medium, examples: [gpt-5.6-terra, gemini-3.1-pro-preview, claude-sonnet-5], efficient: deepseek-v4-pro-0813}
  review_pass1:    {class: C2, effort: medium, examples: [gpt-5.6-terra, gemini-3.1-pro-preview], efficient: deepseek-v4-pro-0813}
  review_final:    {class: C1, effort: high,   examples: [claude-opus-5, gpt-5.6-sol], efficient: claude-fable-5}
  explore_search:  {class: C3, effort: "none", examples: [glm-5.3-flash, deepseek-v4-flash-0731], efficient: gemini-3.7-flash}
  tests_docs:      {class: C3, effort: low,    examples: [glm-5.3-flash, gpt-5.6-luna], efficient: gemini-3.7-flash}
  ui_vision:       {class: C3, overlay: V,     examples: [gemini-3.7-flash, claude-haiku-4.5]}
  repo_wide:       {class: C2, overlay: L,     examples: [deepseek-v4-flash-0731, gemini-3.7-flash], efficient: deepseek-v4-flash-0731}
  algorithms:      {class: C1, overlay: R,     examples: [o4-mini, gpt-5.6-sol], efficient: o4-mini}
  self_hosted:     {class: any, property: O,   by: VRAM, examples: [qwen3.8-27b (24GB), qwen3-235b-a22b (140GB+)]}
  airgapped:       {class: any, property: O,   examples: [qwen3.8-27b, gpt-oss-120b]}
  mechanical:      {class: C5, effort: "none", examples: [ling-3.0-flash, gpt-oss-20b], efficient: solar-pro4}
escalation: on repeated failure, raise class before raising effort
```

Escalation rule: if a subtask fails twice at class N, re-delegate to class N−1
(toward C1) with the failure context attached; do not retry blindly — retries are
where cheap models become expensive (§6.3 rule 3).

## 8. Sources

All numbers: `coding-model-pareto` snapshot **2026-08-27** (`data/tables/2026-08-27_benchmarks.csv`, 
`…_pricing.csv`, `data/merged/…_combined.csv`; figures in `figures/`). Upstream sources as configured in
`codingpareto/collectors/benchmarks.py`:

| Source | URL | Feeds |
|---|---|---|
| Aider Polyglot leaderboard | https://aider.chat/docs/leaderboards/ | `polyglot` (score + \$/task, per effort) |
| Terminal-Bench 2.1 | https://tbench.ai/leaderboard/terminal-bench/2.1 | `terminal_bench_2_1` (score + \$/task) |
| SWE-bench Verified | https://www.swebench.com/ | `swebench_verified` (harnessed entries, some \$/task) |
| Artificial Analysis via OpenRouter | https://openrouter.ai/api/v1/models | `aa_coding_index` + all token pricing |
| llm-stats.com | https://llm-stats.com/leaderboards/llm-leaderboard | SWE-V, SWE-Pro, SciCode, Apex Agents, Coding Arena, code index |
| Arena.ai | https://arena.ai/leaderboard/code , `/agent?category=code` | Arena Code Elo, Agent-Code % |
| LiveCodeBench | https://livecodebench.github.io/leaderboard.html | `livecodebench` |
| BenchLM | https://benchlm.ai/coding | `benchlm_coding` |

## 9. Caveats

- **Benchmarks are not interchangeable.** Arena = human preference; SWE-bench =
  verified issue resolution; indices = composites. Class membership therefore
  requires two independent lenses (§3).
- **Contamination:** public benchmarks leak into training data; SWE-bench Pro and
  LiveCodeBench (time-windowed) mitigate this.
- **Harness dominance:** §6.3 — scores/costs are model+harness properties.
- **Naming noise:** the same weights appear under multiple names across sources
  (`deepseek/deepseek-v4-flash-0731` vs `deepseek-v4-flash-0731`); the tool's
  `normalize.py` reconciles most, not all.
- **VRAM figures are estimates** (§4.4): parameter counts come from model cards, not
  the dataset, and real footprint depends on quantization, KV-cache length and
  framework. Verify against your runtime before purchasing hardware.
- **Unverified entries:** `claude-mythos-preview`, `qwen3.8-flash-next`, `kimi-k2.7-code`
  have scores but no stable pricing yet — treat them as previews (UPDATE guide §3).
- **Prices drift** and vary by provider/region/batch; check OpenRouter before
  committing budget.
- **The ρ ranking is proxy-sensitive** (§3 intro): published cost-per-task beats the
  mixed \$/1M proxy because real token ratios vary 10–100× per workload — where both
  exist, the per-task basis wins (and the ranking can shift).
- Snapshot bias: models released after 2026-08-27 are absent — classify them with §3.


## I.1 Disclaimer

This delegation guide was generated and reviewed by AI, then edited, reviewed and updated
by the author.

---
*Refresh quarterly or on any flagship release: see UPDATE.md.*