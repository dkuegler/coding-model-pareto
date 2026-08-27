"""Pareto frontier computation.

Both dimensions are MINIMIZED here:

  * `score` = benchmark error (e.g. 100 - score %), lower is better
  * `cost`  = price, lower is better

A point (score, cost) dominates another if it is at least as good in both
dimensions (score <=, cost <=) and strictly better in at least one. A point is
on the Pareto frontier if it is not dominated by any other point.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Point:
    key: str      # model name / canonical key
    score: float  # benchmark error (lower is better)
    cost: float   # price (lower is better)
    data: dict

    @property
    def valid(self) -> bool:
        return self.score == self.score and self.cost == self.cost


def is_dominated(p: Point, others: list[Point]) -> bool:
    for q in others:
        if q is p or not q.valid:
            continue
        q_better = q.score < p.score or q.cost < p.cost
        q_not_worse = q.score <= p.score and q.cost <= p.cost
        if q_better and q_not_worse:
            return True
    return False


def pareto_frontier(points: list[Point]) -> list[Point]:
    valid = [p for p in points if p.valid]
    frontier = [p for p in valid if not is_dominated(p, valid)]
    frontier.sort(key=lambda p: p.score)  # ascending error (best first)
    return frontier
