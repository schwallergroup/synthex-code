"""ElaborateStrategy. Ports _generate_strategy (llm_expansion_strategies.py:721)
as reached from the code-ops policy; no retry.

Round 0 of the codegen loop. The original runs this on every expansion unless
``skip_strategy_generation`` is set: the planner's hint names a reaction class,
and this turns it into the prose description of the precursor that the proposal
step reads. With the flag set, the hint goes to the proposal step unchanged.
"""
from __future__ import annotations

from typing import Callable

from synthex_schema.elaborate_pb2 import ElaborateStrategyRequest, ElaborateStrategyResponse

from llm_gateway.client import ApiError
from llm_gateway.prompts import load

SYSTEM = load("elaborate_system.txt")


def render(request: ElaborateStrategyRequest) -> tuple[str, str]:
    user = (
        f"Product SMILES: {request.product_smiles}\n\n"
        f"Reaction hint: {request.reaction_prompt}"
    )
    return SYSTEM, user


def run(request: ElaborateStrategyRequest, ask: Callable[[str, str], str],
        sleep: Callable[[float], None]) -> ElaborateStrategyResponse:
    try:
        return ElaborateStrategyResponse(strategy=ask(*render(request)).strip())
    except ApiError as exc:
        # The original returns the error as the strategy rather than raising, and
        # the proposal step then runs on it. Kept: the text reaches the model either way.
        return ElaborateStrategyResponse(strategy=f"API error during strategy generation: {exc}")
