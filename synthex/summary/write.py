"""summary.csv, route.best.json and strategy_tree.edited.json (summarize_edit_session, build_edited_strategy_tree).

The summary reads the snapshots back from disk. A snapshot without a
verdict is validated through ``validate`` and the verdict spliced into
edit_history.json, as the original's backfill does.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any, Callable, Optional

from synthex.handover.strategy_tree import convert
from synthex.plan.io import load_plan
from synthex.plan.to_tree import op_plan_to_tree
from synthex.run import paths as PATHS
from synthex.summary.rank import SnapshotScore, StockCheck, score_snapshots

PLAN_FILE = re.compile(r"^plan\.iter_(\d+)\.yaml$")
Validate = Callable[[dict[str, Any], int], dict[str, Any]]  # (plan, snapshot) -> feedback dict


def summarize(run_dir: Path, in_stock: Optional[StockCheck], validate: Optional[Validate] = None) -> Optional[int]:
    """Rank the snapshots, write summary.csv and route.best.json; the best snapshot's index."""
    folder = run_dir / PATHS.WORK
    plans = {int(m.group(1)): folder / p.name for p in folder.iterdir() if (m := PLAN_FILE.match(p.name))} \
        if folder.is_dir() else {}
    if not plans:
        return None
    snapshots = {index: load_plan(path) for index, path in plans.items()}

    history_file = run_dir / PATHS.EDIT_HISTORY
    history: dict[str, Any] = {}
    if history_file.exists():
        try:
            history = json.loads(history_file.read_text())
        except Exception:
            history = {}
    feedback = {r["iter"] - 1: r.get("validator_feedback") for r in history.get("iterations") or [] if isinstance(r.get("iter"), int)}

    if validate is not None:
        backfilled = False
        for index in sorted(snapshots):
            if feedback.get(index) is not None:
                continue
            feedback[index] = validate(snapshots[index], index)
            _splice(history, index, feedback[index])
            backfilled = True
        if backfilled and history:
            history_file.write_text(json.dumps(history, indent=2))

    scores = score_snapshots(snapshots, feedback, in_stock)
    _write_csv(run_dir / PATHS.SUMMARY, scores)
    best = next(s for s in scores if s.rank == 1)
    tree = op_plan_to_tree(snapshots[best.snapshot], in_stock)
    (run_dir / PATHS.BEST_ROUTE).write_text(json.dumps([tree], indent=2))
    return best.snapshot


def edited_strategy_tree(run_dir: Path, in_stock: Optional[StockCheck]) -> dict[str, Any]:
    """The rank-1 snapshot of summary.csv, as a strategy tree (no trace: the ops critic never saw it)."""
    with (run_dir / PATHS.SUMMARY).open() as fh:
        best = next((row["plan_file"] for row in csv.DictReader(fh) if int(row["rank"]) == 1), None)
    if best is None:
        raise ValueError(f"summary.csv in {run_dir} has no rank-1 row")
    return convert(op_plan_to_tree(load_plan(run_dir / PATHS.WORK / best), in_stock))


def _write_csv(path: Path, scores: list[SnapshotScore]) -> None:
    with path.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["rank", "snapshot", "plan_file", "n_steps", "solved", "n_blocking"])
        for s in sorted(scores, key=lambda s: s.rank):
            writer.writerow([s.rank, s.snapshot, s.plan_file, s.n_steps, s.solved, "" if s.n_blocking is None else s.n_blocking])


def _splice(history: dict[str, Any], snapshot: int, feedback: Any) -> None:
    iterations = history.setdefault("iterations", [])
    for record in iterations:
        if record.get("iter") == snapshot + 1:
            record["validator_feedback"] = feedback
            return
    iterations.append({"iter": snapshot + 1, "validator_feedback": feedback, "editor": None,
                       "plan_snapshot_path": f"plan.iter_{snapshot}.yaml"})
    iterations.sort(key=lambda r: r.get("iter", 0))
