"""Every file under runs/<idx>/, in one place.

Two levels. The run folder itself holds only what a person or another tool
reads: the report, the final strategy tree and the summary. Everything the
pipeline needs while it works — the search tree it resumes from, the plan of
each edit pass, the traces — sits in ``work/``, so a folder of 300 runs is
browsable and `synthex pack` can put one archive in place of the lot.

``strategy_tree.json``, ``run_metadata.json`` and ``route_analysis*.json`` stay
at the top because SynthAtlas stages those names from a target's own folder.

The paths written *inside* summary.csv and edit_history.json stay as the original
wrote them (``plan.iter_1.yaml``, not ``work/plan.iter_1.yaml``): those files are
compared byte for byte against the recorded runs, so they name the plans
relative to ``work/`` rather than to the run folder.
"""
from __future__ import annotations

from pathlib import Path

WORK = "work"

# Results: what the run is for.
SUMMARY = "summary.csv"
BEST_ROUTE = "route.best.json"
STRATEGY_TREE_EDITED = "strategy_tree.edited.json"
STRATEGY_TREE = "strategy_tree.json"   # also staged by SynthAtlas

# Working files, under work/.
SEARCH_TREE = f"{WORK}/search_tree.json"  # rewritten after every node; not a declared output
SEARCH_DONE = f"{WORK}/search.done"
ROUTES = f"{WORK}/routes.llm_guided.json"
OPS_TRACE = f"{WORK}/ops_trace.jsonl"
VERSIONS = f"{WORK}/versions.json"
EDIT_HISTORY = f"{WORK}/edit_history.json"
CALLS = "calls.jsonl"                  # one line per gateway call; kept in the log archive only
ARCHIVE = "work.tar.gz"


def plan(directory: Path, k: int) -> Path:
    return directory / WORK / f"plan.iter_{k}.yaml"


def work(directory: Path) -> Path:
    """The run's working folder, made if it is not there yet."""
    out = directory / WORK
    out.mkdir(parents=True, exist_ok=True)
    return out
