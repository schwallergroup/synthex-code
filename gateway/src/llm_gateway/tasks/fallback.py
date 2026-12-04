"""FallbackStrategy. Ports _suggest_fallback_strategy (llm_expansion_strategies.py:734)
as reached from the code-ops policy; no retry.
"""
from __future__ import annotations

from typing import Callable

from synthex_schema.fallback_pb2 import StrategyFallbackRequest, StrategyFallbackResponse

from llm_gateway.client import ApiError
from llm_gateway.prompts import load
from llm_gateway.tasks.codegen import failure_text

SYSTEM = load("fallback_system.txt")


def render(request: StrategyFallbackRequest) -> tuple[str, str]:
    lines: list[str] = []
    for failure in list(request.failures)[-5:]:
        lines.append(f"  Proposed: {failure.reactants or '(ops failed)'}")
        lines.append(f"  Critique: {failure_text(failure)}")
        lines.append("")
    user = (
        f"Target product SMILES: {request.product_smiles}\n\n"
        f"Previously attempted reaction hint: {request.reaction_prompt}\n\n"
        f"Failed proposals and critiques:\n" + "\n".join(lines) + "\n"
        f"Suggest a different, simpler retrosynthetic strategy."
    )
    return SYSTEM, user


def run(request: StrategyFallbackRequest, ask: Callable[[str, str], str], sleep: Callable[[float], None]) -> StrategyFallbackResponse:
    try:
        return StrategyFallbackResponse(strategy=ask(*render(request)).strip())
    except ApiError as exc:
        return StrategyFallbackResponse(strategy=f"API error during fallback strategy generation: {exc}")
