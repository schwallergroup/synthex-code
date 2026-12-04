"""Codegen loop: rounds of attempts, the critic, the fallback strategy.

Ports LLMCodeOpsToReactionStrategy._expand_molecule and _propose_and_validate_ops
(llm_code_expansion_strategies.py:91, :195). Round 0 elaborates the planner's
hint into a prose strategy, or runs the hint itself when
skip_strategy_generation is set; each later round asks for a fallback strategy.
The first accepted attempt ends the loop.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, Optional, Sequence

from rdkit import Chem
from synthex_schema.elaborate_pb2 import ElaborateStrategyRequest
from synthex_schema.fallback_pb2 import StrategyFallbackRequest
from synthex_schema.gateway_pb2 import TaskRequest
from synthex_schema.ops import from_proto, to_proto
from synthex_schema.reaction_pb2 import (
    FailedAttempt,
    Molecule as MoleculeMessage,
    ReactionJSONRequest,
    ReactionValidationRequest,
)

from synthex.chem.accounting import accounting
from synthex.chem.maps import without_maps
from synthex.chem.ops import apply
from synthex.chem.views import product_views
from synthex.graph import Molecule
from synthex.search.trace import Trace, entry
from synthex.services.gateway import Gateway

VERSION = "v2"  # the vocabulary codegen writes in


@dataclass(frozen=True)
class Failure:
    """One failed attempt, as the original keeps it and feeds it back."""

    ops: Any  # as the model wrote them; None when the reply was unusable
    text: str
    kind: str  # "exec_error" | "critique" | "other" (FailedAttempt.failure)
    reactants: Optional[str] = None

    def as_dict(self) -> dict[str, Any]:
        """The original's failed_proposals entry, keys in its order."""
        out: dict[str, Any] = {"ops": self.ops}
        if self.reactants is not None:
            out["reactants"] = self.reactants
        out["failure"] = self.text
        return out

    def message(self) -> FailedAttempt:
        out = FailedAttempt(reactants=self.reactants or "", **{self.kind: self.text})
        if self.ops is not None:
            out.ops.CopyFrom(to_proto(self.ops, VERSION))
        return out


@dataclass(frozen=True)
class Accepted:
    reactants: str  # canonical, maps kept
    ops: Any
    conditions: str
    strategy: str
    attempt: int
    reaction_round: int
    model: str


def propose(gateway: Gateway, product: Molecule, hint: str, max_attempts: int, fallback_rounds: int,
            trace: Trace = lambda line: None, failures_out: Optional[list[Failure]] = None,
            elaborate: bool = False) -> Optional[Accepted]:
    """Ops for ``product`` that the critic accepts, or None after every round fails.

    ``failures_out`` collects every failed attempt, so the caller can tell the planner
    why nothing could be made of its disconnection."""
    views = product_views(product.mapped_smiles)
    all_failures: list[Failure] = []
    for reaction_round in range(1 + fallback_rounds):
        if reaction_round == 0:
            # The original elaborates the planner's hint into prose before proposing;
            # skip_strategy_generation passes the hint through instead.
            strategy = _elaborate(gateway, product, hint) if elaborate else hint
        else:
            strategy = _fallback(gateway, product, hint, all_failures)
        failures: list[Failure] = []
        for attempt in range(1, max_attempts + 1):
            accepted = _attempt(gateway, product, views, strategy, failures, attempt, trace)
            if accepted:
                reactants, ops, conditions, model = accepted
                return Accepted(reactants, ops, conditions, strategy, attempt, reaction_round, model)
        all_failures.extend(failures)
    if failures_out is not None:
        failures_out.extend(all_failures)
    return None


def refusal(failures: Sequence[Failure], limit: int = 3, each: int = 220) -> str:
    """Why nothing could be made of a disconnection, worded for the planner.

    The last few failures only: the planner's prompt is the largest in the run, and
    the earlier attempts of a round say much the same as the last.
    """
    if not failures:
        return "No operations could be generated for this disconnection. Propose a different disconnection."
    reasons = []
    for i, failure in enumerate(list(failures)[-limit:], 1):
        whole = " ".join((failure.text or "").split())
        text = whole if len(whole) <= each else whole[:each].rstrip(" ,;:") + "..."
        said = f"the critic rejected it: {text}" if failure.kind == "critique" else text
        reasons.append(f"({i}) {said}" if said.endswith((".", "...", "!", "?")) else f"({i}) {said}.")
    return (f"ReactionJSON could not instantiate this disconnection in {len(failures)} attempts. "
            + " ".join(reasons) + " Propose a different disconnection.")


def _attempt(gateway, product, views, strategy, failures, attempt, trace) -> Optional[tuple[str, Any, str, str]]:
    def log(outcome: str, **fields) -> None:
        trace(entry(product.mapped_smiles, strategy, attempt, outcome, **fields))

    request = ReactionJSONRequest(
        id=uuid.uuid4().hex,
        product=MoleculeMessage(mapped_smiles=product.mapped_smiles),
        views=views,
        strategy=strategy,
        previous=[f.message() for f in failures[-3:]],
    )
    response = gateway.run(TaskRequest(id=request.id, generate_ops=request))
    reply = response.generate_ops
    if reply.HasField("failure"):
        failures.append(Failure(None, reply.failure, "other"))
        outcome = "parse_error" if reply.failure.startswith("JSON parse: ") else "api_error"
        log(outcome, error=reply.failure)
        return None

    ops, conditions, analysis = from_proto(reply.ops), reply.conditions, reply.analysis
    if not ops:
        failures.append(Failure(ops, "no operations returned", "other"))
        log("no_ops", analysis=analysis, ops=ops, conditions=conditions)
        return None
    reactants, error = apply(ops, product.mapped_smiles)
    if error:
        failures.append(Failure(ops, f"Execution error: {error}", "exec_error"))
        log("exec_error", analysis=analysis, ops=ops, exec_error=error, conditions=conditions)
        return None
    mol = Chem.MolFromSmiles(reactants)
    if mol is None:
        failures.append(Failure(ops, "Ops produced an invalid SMILES", "other", reactants))
        log("invalid_smiles", analysis=analysis, ops=ops, reactants=reactants, conditions=conditions)
        return None
    reactants = Chem.MolToSmiles(mol)

    verdict = _critic(gateway, request, reactants)
    log("accepted" if verdict.accepted else "rejected", analysis=analysis, ops=ops, reactants=reactants,
        conditions=conditions, verdict=verdict.accepted, reason=verdict.reason, critique=verdict.critique)
    if verdict.accepted:
        return reactants, ops, conditions, response.model
    failures.append(Failure(ops, verdict.critique or verdict.reason, "critique", reactants))
    return None


def _critic(gateway, request: ReactionJSONRequest, reactants: str):
    unmapped = without_maps(reactants) or reactants  # the caller parsed it already
    critique = ReactionValidationRequest(
        id=request.id,
        views=request.views,
        reactants=unmapped,
        accounting=accounting(request.views.canonical, unmapped),
        strategy=request.strategy,
    )
    return gateway.run(TaskRequest(id=uuid.uuid4().hex, critique_reaction=critique)).critique_reaction


def _elaborate(gateway, product: Molecule, hint: str) -> str:
    request = ElaborateStrategyRequest(product_smiles=product.smiles, reaction_prompt=hint)
    return gateway.run(TaskRequest(id=uuid.uuid4().hex, elaborate_strategy=request)).elaborate_strategy.strategy


def _fallback(gateway, product: Molecule, hint: str, failures: list[Failure]) -> str:
    request = StrategyFallbackRequest(
        product_smiles=product.smiles,
        reaction_prompt=hint,
        failures=[f.message() for f in failures[-5:]],
    )
    return gateway.run(TaskRequest(id=uuid.uuid4().hex, fallback_strategy=request)).fallback_strategy.strategy
