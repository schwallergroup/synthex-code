"""The planner request, and which molecule its reply names.

Ports the inputs CachedLLMVerifierExpansionPolicy._generate_strategic_guidance
builds (llm_guided_expansion_strategies.py:716) and the narrowing to one molecule.
"""
from __future__ import annotations

from typing import Sequence

from synthex_schema.planner_pb2 import PlanNextStepRequest, PlanNextStepResponse, PlanningAttempt, StockFlags

from synthex.graph import Graph, Molecule
from synthex.search.smiles_tree import smiles_tree
from synthex.search.state import SearchState


class PlannerReplyError(ValueError):
    """A non-stop reply that names no frontier molecule."""


def offered(state: SearchState, graph: Graph, depth: int, ignore_stock: bool, min_expansion_depth: int) -> list[Molecule]:
    """The molecules the planner is shown: all of them with ignore_stock or near the root, else the non-stock ones."""
    molecules = state.molecules(graph)
    if ignore_stock or depth < min_expansion_depth:
        return molecules
    return [m for m, flag in zip(molecules, state.in_stock) if not flag]


def plan_request(
    graph: Graph,
    path: list[SearchState],
    molecules: list[Molecule],
    in_stock: list[bool],
    ignore_stock: bool,
    refused: Sequence[PlanningAttempt] = (),
) -> PlanNextStepRequest:
    """``path``: the states from the root to the node being expanded.

    ``refused``: disconnections already asked for at this node that the search
    could not take, so the planner proposes something else."""
    request = PlanNextStepRequest(
        target_smiles=graph.root_molecule.smiles,
        user_constraint=graph.steer_query,
        previous_reactions=smiles_tree([state.molecules(graph) for state in path]),
        molecules=[m.smiles for m in molecules],
        molecules_mapped=[m.mapped_smiles for m in molecules],
        previous_attempts=list(refused),
    )
    if ignore_stock:
        request.mol_solve_states.CopyFrom(StockFlags(in_stock=in_stock))
    return request


def chosen(reply: PlanNextStepResponse, molecules: list[Molecule]) -> Molecule:
    if not reply.HasField("expandable_molecule_index"):
        raise PlannerReplyError("planner reply names no molecule")
    index = reply.expandable_molecule_index
    if not 0 <= index < len(molecules):
        raise PlannerReplyError(f"planner index {index} outside {len(molecules)} molecules")
    return molecules[index]
