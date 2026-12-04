"""The one frontier replay loop under render_plan, op_plan_to_tree and propagate_map_ids.

Each step's product is the first frontier molecule carrying every map its ops
need; it is replaced by the step's precursors, numbered in the renderer's
numbering (unique across the route). Callers word the errors as the original does.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterator

from rdkit import Chem

from synthex.chem.ops import apply
from synthex.plan.maps import assign_offset_maps, maps_in, required_map_ids, strip_maps

REPLAY_VOCABULARY = "v1"  # permissive: replays both v2 search routes and historical v1 plans


@dataclass(eq=False)
class Entry:
    mapped: str
    plain: str
    in_stock: bool


class ReplayError(ValueError):
    def __init__(self, kind: str, step_id: Any, **detail: Any) -> None:
        super().__init__(kind)
        self.kind, self.step_id, self.detail = kind, step_id, detail


def entry(mapped: str, in_stock: Callable[[str], bool]) -> Entry:
    plain = strip_maps(mapped)
    return Entry(mapped, plain, in_stock(plain))


def replay(target: Entry, steps: list[dict[str, Any]], in_stock: Callable[[str], bool]) -> Iterator[tuple[dict[str, Any], Entry, list[Entry], list[Entry]]]:
    """Per step: (step, its product, its new precursors, the frontier after it)."""
    frontier = [target]
    taken = maps_in(target.mapped)
    for step in steps:
        ops = step.get("ops") or []
        if any(op.get("op") == "__interpolated__" for op in ops):
            raise ReplayError("interpolated", step.get("id"))
        required = required_map_ids(ops)
        index = next((i for i, m in enumerate(frontier) if required.issubset(maps_in(m.mapped))), None)
        if index is None:
            raise ReplayError("no_product", step.get("id"), maps=sorted(required), frontier=len(frontier))
        product = frontier.pop(index)
        reactants, error = apply(ops, product.mapped, vocabulary=REPLAY_VOCABULARY)
        if error:
            raise ReplayError("exec", step.get("id"), error=error)
        mol = Chem.MolFromSmiles(reactants)
        if mol is None:
            raise ReplayError("unparseable", step.get("id"), reactants=reactants)
        fragments = Chem.GetMolFrags(mol, asMols=True, sanitizeFrags=True)
        for fragment in fragments:
            assign_offset_maps(fragment, taken)
        new = [entry(Chem.MolToSmiles(f), in_stock) for f in fragments]
        frontier.extend(new)
        yield step, product, new, frontier
