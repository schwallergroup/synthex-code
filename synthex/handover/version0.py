"""Version 0: the searched route as a lean plan (tree_to_op_plan, route_ops/tree_to_plan.py).

Steps in DFS pre-order of the route, ids S1..Sn; desc = strategy, else the
planner's hint; the ops rewritten into the renderer's numbering, or kept as
searched when the route cannot be followed (then the plan may not render).
``match_maps`` is for routes searched with v2 numbering (see propagate).
"""
from __future__ import annotations

from typing import Any

from synthex.plan.propagate import propagate_map_ids


def tree_to_op_plan(route: dict[str, Any], match_maps: bool = False) -> dict[str, Any]:
    if route.get("type") != "mol":
        raise ValueError("route_dict must be a route tree rooted at a 'mol' node")
    reactions: list[dict[str, Any]] = []

    def walk(mol_node: dict[str, Any]) -> None:
        for reaction in mol_node.get("children") or []:
            reactions.append(reaction)
            for child in reaction.get("children") or []:
                walk(child)

    walk(route)
    if not reactions:
        return {"target": route.get("smiles", ""), "steps": []}

    first = reactions[0].get("metadata", {}) or {}
    mapped = first.get("mapped_reaction_smiles", "")
    target = mapped.split(">>", 1)[0] if ">>" in mapped else first.get("mapped_product_smiles") or route.get("smiles", "")

    steps, to_propagate = [], []
    for i, reaction in enumerate(reactions, start=1):
        meta = reaction.get("metadata", {}) or {}
        ops = meta.get("operations")
        if ops is None:
            ops = [{"op": "__interpolated__", "reason": "no operations in metadata"}]
        step: dict[str, Any] = {"id": f"S{i}", "desc": meta.get("strategy") or meta.get("reaction_prompt") or meta.get("original_strategy") or ""}
        if meta.get("step_rationale"):
            step["step_rationale"] = meta["step_rationale"]
        if meta.get("reaction_conditions"):
            step["reaction_conditions"] = meta["reaction_conditions"]
        step["ops"] = ops
        steps.append(step)
        to_propagate.append({"ops": ops, "mapped_reaction_smiles": meta.get("mapped_reaction_smiles", "")})

    rewritten = propagate_map_ids(target, to_propagate, match_maps)
    if rewritten is not None:
        for step, ops in zip(steps, rewritten):
            step["ops"] = ops
    return {"target": target, "steps": steps}
