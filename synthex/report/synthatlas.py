"""The two files SynthAtlas reads beside a run's strategy trees, so its site and
PDF export work on a synthex run.

SynthAtlas (the original's report script) stages `run_metadata.json`,
`strategy_tree[.edited].json` and `route_analysis[.edited].json` per target, and
its builder **ignores a target with no route_analysis file at all**. The route
itself comes from the strategy tree, which synthex already writes; the analysis
file only annotates it, and every field is read with a default.

The original filled it from the route analyzer, an LLM pass synthex does not port. So synthex fills it from what the run already paid for: the validator's
verdict on the version the summary ranked first, and the route's own leaves.
No field is invented — anything synthex cannot know is left out, and the site
shows those sections as blank.

SynthAtlas also reads `solved` from a `linear_pathways.json`, which synthex does
not write: it would hold no pathways, and SynthAtlas stages a fixed list of file
names that excludes it anyway. Its index shows such a route as unsolved until
that is settled on the SynthAtlas side.
"""
from __future__ import annotations

import csv
import json
import time
from pathlib import Path
from typing import Any, Optional

from synthex.edit.feedback import count_blocking, is_blocking, is_resolved
from synthex.run import paths

METADATA = "run_metadata.json"
ANALYSIS = "route_analysis.edited.json"


def run_metadata(idx: str, target_smiles: str, steer_query: str, config: Path,
                 started_at: Optional[str] = None) -> list[dict[str, Any]]:
    """The original's run_metadata.json: a list of run records, newest last."""
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    return [{
        "idx": idx,
        "target_smiles": target_smiles,
        "steer_query": steer_query,
        "effective_steer_query": steer_query,
        "config_file": str(config),
        "started_at": started_at or now,
        "finished_at": now,
    }]


def ranked_verdict(history: dict[str, Any], snapshot: Optional[int]) -> Optional[dict[str, Any]]:
    """The validator's feedback on the snapshot the summary ranked first.

    `iter=k` carries the verdict on snapshot `k-1` (the edit loop's convention),
    so the ranked snapshot's verdict is the record with `iter == snapshot + 1`."""
    if snapshot is None:
        return None
    for record in history.get("iterations") or []:
        if record.get("iter") == snapshot + 1:
            return record.get("validator_feedback")
    return None


def best_row(run_dir: Path) -> Optional[dict[str, str]]:
    summary = run_dir / paths.SUMMARY
    if not summary.exists():
        return None
    rows = list(csv.DictReader(summary.open()))
    return rows[0] if rows else None


def leaves(route: dict[str, Any]) -> list[tuple[str, bool]]:
    """Every molecule the route stops at, with whether it is in stock."""
    out: list[tuple[str, bool]] = []

    def walk(node: dict[str, Any]) -> None:
        children = node.get("children") or []
        if node.get("type") == "mol" and not children:
            out.append((node.get("smiles", ""), bool(node.get("in_stock"))))
        for child in children:
            walk(child)

    walk(route)
    return out


def route_analysis(run_dir: Path) -> dict[str, Any]:
    """What synthex knows about its best route, in SynthAtlas's shape."""
    row = best_row(run_dir)
    history = json.loads((run_dir / paths.EDIT_HISTORY).read_text()) if (run_dir / paths.EDIT_HISTORY).exists() else {}
    snapshot = int(row["snapshot"]) if row and row.get("snapshot", "").isdigit() else None
    verdict = ranked_verdict(history, snapshot) or {}

    out: dict[str, Any] = {"generated_by": "synthex (no route analyzer; validator verdict and route leaves only)"}
    if row:
        solved = row.get("solved") == "True"
        out["convergence"] = {"total_steps": int(row["n_steps"]) if row.get("n_steps", "").isdigit() else None}
        # Only what the files say: with no edit history there is no pass count to quote.
        passes = len(history.get("iterations") or [])
        ranked = f"plan.iter_{snapshot} ranked first" if snapshot is not None else "one version"
        of_passes = f" of {passes} edit passes" if passes else ""
        out["route_summary"] = {"summary": (
            f"{row.get('n_steps', '?')} steps, {'every leaf in stock' if solved else 'not every leaf in stock'}, "
            f"{row.get('n_blocking', '?')} blocking problems at the validator's last check "
            f"({ranked}{of_passes})."
        )}
    if verdict:
        blocking = count_blocking(verdict) or 0
        out["feasibility_verdict"] = {
            "overall_rating": "resolved" if is_resolved(verdict) else f"{blocking} blocking",
            "one_line_summary": verdict.get("overall_feedback", ""),
            "top_risks": [
                {"rank": rank, "risk": f"Step {step.get('step_id')}: {step.get('feedback', '')}",
                 "mitigation": step.get("severity") or "blocking"}
                for rank, step in enumerate((s for s in verdict.get("problematic_steps") or [] if is_blocking(s)), 1)
            ],
        }
        # Not also route_score.summary: SynthAtlas picks any sentence with "constraint" in it
        # out of these prose fields and shows it as the user's constraint, and the validator
        # saying "satisfies all user constraints" is not the user's constraint.

    best = run_dir / paths.BEST_ROUTE
    if best.exists():
        routes = json.loads(best.read_text())
        route = routes[0] if isinstance(routes, list) and routes else routes
        if isinstance(route, dict):
            out["starting_materials"] = {"building_blocks": [
                {"smiles": smiles, "availability": "in stock" if in_stock else "not in stock"}
                for smiles, in_stock in leaves(route)
            ]}
    return out


def write(run_dir: Path, idx: str, target_smiles: str, steer_query: str, config: Path) -> None:
    """Write the files SynthAtlas reads, beside the run's other outputs."""
    (run_dir / METADATA).write_text(json.dumps(run_metadata(idx, target_smiles, steer_query, config), indent=2))
    (run_dir / ANALYSIS).write_text(json.dumps(route_analysis(run_dir), indent=2))

