"""FixedOrchestrator: the search as one chain.

Expand the current node and take its one child, until the planner stops, the
node's proposals run out, or step_limit is passed. A disconnection the search
cannot use — nothing the critic would accept, or a child it cannot take (a
cycle, the product again, a precursor that will not sanitise) — goes back to
the planner as a refusal rather than ending the run; ``max_proposals``
bounds that, so a planner that keeps proposing the same thing cannot burn the
budget. Ports the expansion of
LLMGuidedMctsNode.expand_async with CachedLLMVerifierExpansionPolicy at W=1
(node.py:944, :1299; llm_guided_expansion_strategies.py:1375).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Callable, Optional

from synthex_schema.gateway_pb2 import TaskRequest
from synthex_schema.planner_pb2 import PlanNextStepResponse

from synthex_schema.planner_pb2 import PlanningAttempt

from synthex.graph import Graph, Instance, Molecule
from synthex.guard import Guard, allow_all, check
from synthex.search import codegen
from synthex.search.planner import chosen, offered, plan_request
from synthex.search.state import InStock, SearchState
from synthex.search.trace import Trace
from synthex.services.gateway import Gateway


@dataclass(frozen=True)
class Settings:
    step_limit: int = 20
    ignore_stock: bool = True
    min_expansion_depth: int = 3
    max_attempts: int = 3
    fallback_rounds: int = 3
    prune_cycles: bool = True
    max_proposals: int = 3  # disconnections asked for at one node before the search gives up
    elaborate_strategy: bool = False  # round 0 elaborates the planner's hint


@dataclass
class Search:
    """The chain so far: states from the root, the instance between each pair, each node's plan."""

    states: list[SearchState]
    instances: list[str] = field(default_factory=list)
    plans: list[Optional[PlanNextStepResponse]] = field(default_factory=list)  # None: planner stopped


def run(
    gateway: Gateway,
    graph: Graph,
    in_stock: InStock,
    settings: Settings,
    search: Optional[Search] = None,
    saved: Callable[[Graph, Search], None] = lambda graph, search: None,
    trace: Trace = lambda line: None,
    guard: Guard = allow_all,
) -> Search:
    """Run, or continue ``search`` (resume), from its last node; ``saved`` is called after every node.

    Each step (plan_next_step, generate_ops, add_reaction) passes ``guard`` first."""
    search = search or Search([SearchState.root(graph, in_stock)])
    step = len(search.instances)  # a resumed search counts from its depth
    while True:
        step += 1
        if step > settings.step_limit:
            return search
        child = _expand(gateway, graph, search, in_stock, settings, trace, guard)
        if child is None:
            saved(graph, search)
            return search
        instance, state = child
        search.instances.append(instance.id)
        search.states.append(state)
        saved(graph, search)


def _expand(gateway, graph, search: Search, in_stock: InStock, settings: Settings, trace: Trace,
            guard: Guard) -> Optional[tuple[Instance, SearchState]]:
    """The chain's next step, or None when the search should end here."""
    state, depth = search.states[-1], len(search.instances)
    refused: list[PlanningAttempt] = []

    for _ in range(max(1, settings.max_proposals)):
        molecules = offered(state, graph, depth, settings.ignore_stock, settings.min_expansion_depth)
        check(guard, "plan_next_step", {"molecules": [m.smiles for m in molecules]})
        flags = [in_stock(m) for m in molecules]
        request = plan_request(graph, search.states, molecules, flags, settings.ignore_stock, refused)
        plan = gateway.run(TaskRequest(id=uuid.uuid4().hex, plan_next_step=request)).plan_next_step
        if plan.stop:
            search.plans.append(None)
            return None
        search.plans.append(plan)

        product = chosen(plan, molecules)
        check(guard, "generate_ops", {"product": product.mapped_smiles, "reaction": plan.next_forward_reaction})
        failures: list[codegen.Failure] = []
        accepted = codegen.propose(gateway, product, plan.next_forward_reaction, settings.max_attempts,
                                   settings.fallback_rounds, trace, failures_out=failures,
                                   elaborate=settings.elaborate_strategy)
        if accepted is None:
            refused.append(PlanningAttempt(disconnection=plan.next_forward_reaction,
                                           refusal=codegen.refusal(failures)))
            continue

        check(guard, "add_reaction", {"product": product.mapped_smiles, "reactants": accepted.reactants,
                                      "ops": accepted.ops})
        made = graph.add_reaction(
            product.id,
            accepted.reactants,
            accepted.ops,
            reaction_prompt=plan.next_forward_reaction,
            strategy=accepted.strategy,
            step_rationale=plan.next_step_rationale if plan.HasField("next_step_rationale") else None,
            reaction_conditions=accepted.conditions,
            origin={
                "policy_name": "llm_guided",
                "llm_model": accepted.model,
                "attempt": accepted.attempt,
                "reaction_round": accepted.reaction_round,
            },
        )
        refusal = _refusal(graph, made, product, state, settings, search)
        if refusal is None:
            _, instance = made
            precursors = graph.precursors(instance.id)
            return instance, state.child(graph, product.id, precursors, in_stock)
        refused.append(PlanningAttempt(disconnection=plan.next_forward_reaction, refusal=refusal))
    return None


def _ancestors(graph: Graph, search: Search, product: str) -> set[str]:
    """InChI keys of the nodes between this one and the target, ascending the tree.

    A node's ancestors are found by going up the edges that made it, never by
    what else the tree holds: a molecule hanging under another branch is not an
    ancestor of this one, so proposing it is convergence and not a cycle.
    """
    steps = [graph.instances[i] for i in search.instances]
    above: dict[str, list[str]] = {}
    for step in steps:
        for reactant in step.reactants:
            above.setdefault(reactant, []).append(step.product)
    keys: set[str] = set()
    pending, seen = [product], {product}
    while pending:
        molecule = pending.pop(0)
        for parent in above.get(molecule, []):
            if parent in seen:
                continue
            seen.add(parent)
            keys.add(graph.molecules[parent].inchi_key)
            pending.append(parent)
    return keys


def _refusal(graph: Graph, made, product: Molecule, state: SearchState, settings: Settings,
             search: Search) -> Optional[str]:
    """Why the search cannot take this child, worded for the planner; None if it can.

    Ports the checks ``_check_child_reaction`` makes, which the original used to end the
    search on; here each one is something the planner is told instead.
    """
    if made is None:
        return ("The operations produced a precursor that is not a valid molecule. "
                "Propose a different disconnection.")
    precursors = graph.precursors(made[1].id)
    if len(precursors) == 1 and precursors[0].inchi_key == product.inchi_key:
        return (f"This reaction returned {product.smiles} unchanged, so it is not a disconnection. "
                "Propose a different disconnection.")
    if settings.prune_cycles:
        # The product itself is in the set for a malformed X -> X + Y, which no
        # disconnection produces; a symmetric X -> M + M is not caught, since M
        # is not above X.
        ancestors = _ancestors(graph, search, product.id) | {product.inchi_key}
        seen = [m for m in precursors if m.inchi_key in ancestors]
        if seen:
            names = ", ".join(m.smiles for m in seen)
            return (f"{names} already exists as a direct ancestor of this node. "
                    "Propose a different disconnection.")
    return None
