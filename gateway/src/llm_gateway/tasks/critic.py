"""CritiqueReaction. Ports _validate (llm_expansion_strategies.py:874): no retry;
an API or parse error is a rejection with the error as its reason.
"""
from __future__ import annotations

from typing import Callable

from synthex_schema.reaction_pb2 import ReactionValidationRequest, ReactionValidationResponse

from llm_gateway.client import ApiError
from llm_gateway.prompts import load
from llm_gateway.tasks.jsontext import parse_llm_json
from llm_gateway.tasks.views import product_block

SYSTEM = load("critic_system.txt")
ACCOUNTING_HEAD = "## Atom & Stereo Accounting (computed with RDKit — authoritative)\n"


def render(request: ReactionValidationRequest) -> tuple[str, str]:
    accounting = f"{ACCOUNTING_HEAD}{request.accounting}\n\n" if request.accounting else ""
    user = (
        f"## Target Product (multiple representations)\n{product_block(request.views)}\n\n"
        f"## Proposed Reactant(s)\n{request.reactants}\n\n"
        f"{accounting}"
        f"## Reaction Strategy\n{request.strategy}"
    )
    return SYSTEM, user


def run(request: ReactionValidationRequest, ask: Callable[[str, str], str], sleep: Callable[[float], None]) -> ReactionValidationResponse:
    out = ReactionValidationResponse(id=request.id)
    try:
        text = ask(*render(request))
    except ApiError as exc:
        out.reason, out.critique = exc.kind, str(exc)
        return out
    try:
        verdict = parse_llm_json(text)
        out.accepted = str(verdict.get("verdict", "")).upper().strip() == "YES"
        out.reason = verdict.get("reason", "")
        out.critique = verdict.get("critique", "")
    except Exception as exc:
        out.Clear()
        out.id, out.reason = request.id, str(exc)
    return out
