"""op_plan_to_tree: a plan as a nested mol / reaction route tree (route_ops/executor.py:117).

The shape ReactionTree.to_dict() gives; summary writes route.best.json from it.
"""
from __future__ import annotations

from typing import Any, Callable, Optional

from synthex.plan.replay import Entry, ReplayError, entry, replay


def op_plan_to_tree(plan: dict[str, Any], in_stock: Optional[Callable[[str], bool]] = None) -> dict[str, Any]:
    in_stock = in_stock or (lambda smiles: False)
    root = entry(plan["target"], in_stock)
    nodes = {id(root): _mol_node(root)}
    try:
        for step, product, new, _ in replay(root, plan.get("steps", []), in_stock):
            children = [_mol_node(m) for m in new]
            nodes.update({id(m): c for m, c in zip(new, children)})
            metadata: dict[str, Any] = {
                "operations": step.get("ops") or [],
                "mapped_reaction_smiles": f"{product.mapped}>>{'.'.join(m.mapped for m in new)}",
                "reaction_prompt": step.get("desc", ""),
                "from_route_ops_plan": True,
            }
            for key in ("id", "step_rationale", "reaction_conditions"):
                if step.get(key):
                    metadata["step_id" if key == "id" else key] = step[key]
            nodes[id(product)]["children"] = [{
                "type": "reaction",
                "smiles": f"{product.plain}>>{'.'.join(m.plain for m in new)}",
                "is_reaction": True,
                "metadata": metadata,
                "children": children,
            }]
    except ReplayError as err:
        raise ValueError(_message(err)) from None
    return nodes[id(root)]


def _mol_node(m: Entry) -> dict[str, Any]:
    return {"type": "mol", "smiles": m.plain, "is_chemical": True, "in_stock": m.in_stock, "children": []}


def _message(err: ReplayError) -> str:
    step, d = err.step_id, err.detail
    return {
        "interpolated": (f"step {step}: ops contain '__interpolated__' placeholder — plan was built from a tree whose "
                         "cached step lacked operations metadata; cannot replay deterministically"),
        "no_product": f"step {step}: op map ids {d.get('maps')} not found in any frontier mol (frontier size {d.get('frontier')})",
        "exec": f"step {step}: execute_ops failed: {d.get('error')}",
        "unparseable": f"step {step}: produced unparseable reactant SMILES: {d.get('reactants')!r}",
    }[err.kind]
