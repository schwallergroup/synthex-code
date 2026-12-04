"""SearchState: one node's frontier, in order.

The frontier holds molecule ids in the order the planner sees and indexes
them: the parent's frontier minus the expanded occurrence, the precursors
appended in executor order.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from synthex.graph import Graph, Molecule

InStock = Callable[[Molecule], bool]


@dataclass(frozen=True)
class SearchState:
    frontier: tuple[str, ...]  # molecule ids
    in_stock: tuple[bool, ...]  # one per frontier molecule

    @classmethod
    def root(cls, graph: Graph, in_stock: InStock) -> SearchState:
        return cls._make(graph, (graph.root,), in_stock)

    def child(self, graph: Graph, expanded: str, precursors: list[Molecule], in_stock: InStock) -> SearchState:
        frontier = tuple(m for m in self.frontier if m != expanded) + tuple(m.id for m in precursors)
        return self._make(graph, frontier, in_stock)

    def molecules(self, graph: Graph) -> list[Molecule]:
        return [graph.molecules[m] for m in self.frontier]

    @classmethod
    def _make(cls, graph: Graph, frontier: tuple[str, ...], in_stock: InStock) -> SearchState:
        frontier = _once_per_key(graph, frontier)
        molecules = [graph.molecules[m] for m in frontier]
        return cls(frontier, tuple(in_stock(m) for m in molecules))


def _once_per_key(graph: Graph, frontier: tuple[str, ...]) -> tuple[str, ...]:
    """The frontier with each molecule kept once, the earliest occurrence winning.

    A molecule is a molecule: two branches meeting at one compound hold two
    occurrences of it, and offering both expanded it twice, down two separate
    subtrees.
    """
    seen: set[str] = set()
    kept = []
    for m in frontier:
        key = graph.molecules[m].inchi_key
        if key not in seen:
            seen.add(key)
            kept.append(m)
    return tuple(kept)
