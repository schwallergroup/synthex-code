"""Ranking an edit session's snapshots (route_ops/summary.py).

Best first: fewest blocking steps (no verdict sorts last), solved over
unsolved, fewest steps, earliest snapshot.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Optional

from synthex.edit.feedback import count_blocking
from synthex.plan.render import render_plan

StockCheck = Callable[[str], bool]


@dataclass
class SnapshotScore:
    snapshot: int
    plan_file: str
    n_steps: int
    solved: bool
    n_blocking: Optional[int]
    rank: int = 0


def plan_is_solved(plan: dict[str, Any], in_stock: Optional[StockCheck]) -> bool:
    steps = render_plan(plan, in_stock).get("steps") or []
    if not steps:
        plain = re.sub(r":\d+", "", plan.get("target", "")).replace("[", "").replace("]", "")
        return bool(in_stock and in_stock(plain))
    return bool((steps[-1].get("rendered") or {}).get("solved", False))


def score_snapshots(snapshots: dict[int, dict[str, Any]], feedback: dict[int, Optional[dict[str, Any]]],
                    in_stock: Optional[StockCheck]) -> list[SnapshotScore]:
    scores = []
    for index, plan in sorted(snapshots.items()):
        try:
            solved = plan_is_solved(plan, in_stock)
        except Exception:  # a snapshot that does not render is unsolved, not fatal
            solved = False
        scores.append(SnapshotScore(index, f"plan.iter_{index}.yaml", len(plan.get("steps") or []), solved,
                                    count_blocking(feedback.get(index))))

    def key(s: SnapshotScore) -> tuple:
        return (float("inf") if s.n_blocking is None else s.n_blocking, 0 if s.solved else 1, s.n_steps, s.snapshot)

    for rank, score in enumerate(sorted(scores, key=key), start=1):
        score.rank = rank
    return scores
