"""The edit session: validate, edit, repeat (run_edit_loop).

Iteration k validates snapshot k-1; if the verdict resolves, the session ends
clean, otherwise the editor writes snapshot k. An unclean exit gets one
trailing validation of the last snapshot. Every snapshot and verdict also goes
into the graph's version store. edit_history.json is rewritten after every
pass, so a killed session keeps what it did.
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Callable

from synthex_schema.gateway_pb2 import TaskRequest
from synthex_schema.validator_pb2 import ValidateRouteRequest

from synthex.edit.editor import Editor
from synthex.edit.feedback import is_resolved, to_dict
from synthex.graph import EditPass, Graph, ToolCall
from synthex.plan.io import plan_to_yaml, save_plan
from synthex.run import paths
from synthex.plan.render import render_plan
from synthex.services.gateway import Gateway

StockCheck = Callable[[str], bool]


def validate(gateway: Gateway, graph: Graph, plan: dict[str, Any], in_stock: StockCheck) -> dict[str, Any]:
    """The validator's verdict on a plan, as edit_history.json keeps it."""
    request = ValidateRouteRequest(
        target_smiles=graph.target_smiles,
        user_constraint=graph.steer_query or "",
        rendered_plan_yaml=plan_to_yaml(render_plan(plan, in_stock, strip_frontier_maps=False)),
    )
    return to_dict(gateway.run(TaskRequest(id=uuid.uuid4().hex, validate_route=request)).validate_route)


def run_edit(run_dir: Path, graph: Graph, plan: dict[str, Any], gateway: Gateway, editor: Editor,
             in_stock: StockCheck, max_edit_iterations: int = 6) -> dict[str, Any]:
    """Edit ``plan`` (version 0); writes plan.iter_k.yaml and edit_history.json; returns the history."""
    versions = graph.versions
    versions.add(plan["target"], plan["steps"])
    save_plan(plan, paths.plan(run_dir, 0))
    records: list[dict[str, Any]] = []
    snapshots = {0: plan}
    clean = False

    def write_history() -> dict[str, Any]:
        history = {
            "iterations": records,
            "terminated_clean": clean,
            "max_edit_iterations": max_edit_iterations,
            "input_plan_path": "plan.iter_0.yaml",
            "final_routes_path": "route.best.json",
        }
        (run_dir / paths.EDIT_HISTORY).write_text(json.dumps(history, indent=2))
        return history

    for it in range(1, max_edit_iterations + 1):
        feedback = validate(gateway, graph, plan, in_stock)
        versions.add_verdict(it - 1, f"iter_{it - 1}", feedback)
        if is_resolved(feedback):
            records.append({"iter": it, "validator_feedback": feedback, "editor": None,
                            "plan_snapshot_path": f"plan.iter_{it - 1}.yaml"})
            clean = True
            break
        result = editor.edit(target_smiles=graph.target_smiles, strategy_prompt=graph.steer_query, feedback=feedback,
                             plan=plan, iteration=it, max_edit_iterations=max_edit_iterations,
                             history=list(records), snapshots=dict(snapshots))
        plan = snapshots[it] = result.edited_plan
        calls = tuple(ToolCall(c["turn"], c["name"], c["args"], c["ok"], c["result"], c["turn_reasoning"])
                      for c in result.tool_calls)
        versions.add(plan["target"], plan["steps"], parent=it - 1, made_by=EditPass(result.edit_log, result.turns, calls))
        save_plan(plan, paths.plan(run_dir, it))
        records.append({
            "iter": it,
            "validator_feedback": feedback,
            "editor": {
                "edit_log": result.edit_log,
                "turns": result.turns,
                "tool_calls": [{"turn": c["turn"], "name": c["name"], "args": c["args"], "ok": c["ok"],
                                "result_summary": c["result"][:240], "turn_reasoning": c["turn_reasoning"]}
                               for c in result.tool_calls],
            },
            "plan_snapshot_path": f"plan.iter_{it}.yaml",
        })

    if not clean:
        feedback = validate(gateway, graph, plan, in_stock)
        versions.add_verdict(max_edit_iterations, f"iter_{max_edit_iterations}", feedback)
        records.append({"iter": max_edit_iterations + 1, "validator_feedback": feedback, "editor": None,
                        "plan_snapshot_path": f"plan.iter_{max_edit_iterations}.yaml"})
        clean = is_resolved(feedback)
    return write_history()
