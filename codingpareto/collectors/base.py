"""Base class for pluggable coding-benchmark sources.

To add a new benchmark source:

1. subclass `BenchmarkSource`,
2. set `name`, `benchmark` (tag written to merged rows), `source_url`,
3. implement `collect()` returning rows with at least::

       model, benchmark, score, source

   (optionally `cost_per_task`, `total_cost`, `n_tests`, `command`),
4. register the instance in `collectors/benchmarks.BENCH_COLLECTORS`.
"""

from __future__ import annotations


class BenchmarkSource:
    name: str = ""
    benchmark: str = ""
    source_url: str = ""
    score_label: str = "score (%, higher better)"

    def collect(self, n_tests: int | None = None, **kwargs) -> list[dict]:
        raise NotImplementedError(
            f"{type(self).__name__} must implement collect()")

    def row(self, model, score, *, cost_per_task=None, total_cost=None,
            n_tests=None, command="", **extra) -> dict:
        r = {
            "model": model,
            "benchmark": self.benchmark,
            "score": score,
            "cost_per_task": cost_per_task,
            "total_cost": total_cost,
            "n_tests": n_tests,
            "command": command,
            "source": self.name,
            **extra,
        }
        return r