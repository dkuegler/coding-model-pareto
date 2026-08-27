"""Collector registry."""

from .base import BenchmarkSource
from .benchmarks import (BENCH_COLLECTORS, ALL_BENCH, run_all_bench,
                         AiderPolyglot, OpenRouterAA, TBenchTerminalBench,
                         SWEBenchVerified, LiveCodeBench, LiveCodeBenchPro,
                         BenchLM, ArenaAgentCode, ArenaCode,
                         LlmStatsSweBenchVerified, LlmStatsSweBenchPro,
                         LlmStatsSciCode, LlmStatsApexAgents,
                         LlmStatsCodingArena, LlmStatsCodeIndex)
from .pricing import PRICING_COLLECTORS, ALL_PRICING, run_all_pricing, openrouter

__all__ = [
    "BenchmarkSource", "BENCH_COLLECTORS", "ALL_BENCH", "run_all_bench",
    "AiderPolyglot", "OpenRouterAA", "TBenchTerminalBench", "SWEBenchVerified",
    "LiveCodeBench", "LiveCodeBenchPro", "BenchLM", "ArenaAgentCode", "ArenaCode",
    "LlmStatsSweBenchVerified", "LlmStatsSweBenchPro", "LlmStatsSciCode",
    "LlmStatsApexAgents", "LlmStatsCodingArena", "LlmStatsCodeIndex",
    "PRICING_COLLECTORS", "ALL_PRICING", "run_all_pricing", "openrouter",
]
