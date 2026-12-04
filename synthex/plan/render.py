"""render_plan: a plan with each step's frontier and the route summary (route_ops/render.py).

What the validator and the editor read. The error texts reach the
editor as tool output, so they are the original's, word for word.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Callable, Optional

from synthex.plan.replay import ReplayError, entry, replay


def render_plan(plan: dict[str, Any], in_stock: Optional[Callable[[str], bool]] = None,
                strip_frontier_maps: bool = False, up_to: int | str | None = None) -> dict[str, Any]:
    in_stock = in_stock or (lambda smiles: False)
    cutoff = _resolve_up_to(plan, up_to)
    out = deepcopy(plan)
    route, snapshots = [], []
    try:
        for step, product, new, frontier in replay(entry(plan["target"], in_stock), out["steps"][:cutoff], in_stock):
            rendered = [{"smi": m.plain if strip_frontier_maps else m.mapped, "in_stock": m.in_stock, "is_leaf": False}
                        for m in frontier]
            snapshots.append((rendered, [m.mapped for m in frontier]))
            step["rendered"] = {"frontier": rendered, "solved": bool(frontier) and all(m.in_stock for m in frontier)}
            route.append({"id": step["id"], "smiles": f"{product.plain}>>{'.'.join(m.plain for m in new)}"})
            leaves = {m.mapped for m in frontier}
    except ReplayError as err:
        raise ValueError(_message(err)) from None
    for step in out["steps"][cutoff:]:
        step.pop("rendered", None)
    for rendered, mapped in snapshots:
        for item, smiles in zip(rendered, mapped):
            item["is_leaf"] = smiles in leaves
    out["route"] = route
    return out


def _resolve_up_to(plan: dict[str, Any], up_to: int | str | None) -> int:
    steps = plan.get("steps") or []
    if up_to is None:
        return len(steps)
    if isinstance(up_to, int):
        if up_to < 1 or up_to > len(steps):
            raise ValueError(f"up_to={up_to} out of range [1, {len(steps)}]")
        return up_to
    for i, step in enumerate(steps, start=1):
        if step.get("id") == up_to:
            return i
    raise ValueError(f"up_to={up_to!r} matches no step id in plan")


def _message(err: ReplayError) -> str:
    step, d = err.step_id, err.detail
    return {
        "interpolated": f"step {step}: ops contain '__interpolated__' placeholder; plan cannot be rendered deterministically",
        "no_product": f"step {step}: op map ids {d.get('maps')} not in any frontier mol (frontier size {d.get('frontier')})",
        "exec": f"step {step}: execute_ops failed: {d.get('error')}",
        "unparseable": f"step {step}: unparseable reactants {d.get('reactants')!r}",
    }[err.kind]
