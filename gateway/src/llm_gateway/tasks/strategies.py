"""GenerateStrategies: N one-sentence strategies for a target.

Ports StrategyGenerator.generate (agent_search/strategy_generator.py): the
system prompt with its four slots filled, the user message built from the target
and its options, the reply's JSON `strategies` list, capped at what was asked
for. Retried 3 times with 5 s between, as the agent's decorator does.
"""
from __future__ import annotations

from typing import Callable

from synthex_schema.strategies_pb2 import GenerateStrategiesRequest, GenerateStrategiesResponse

from llm_gateway.prompts import load
from llm_gateway.tasks.jsontext import parse_llm_json

TEMPLATE = load("strategies_system.txt")
STOCK_SECTION = load("strategies_stock_section.txt")
STOCK_SENTENCE = load("strategies_stock_sentence.txt")
ATTEMPTS, BACKOFF_S = 3, 5


def render(request: GenerateStrategiesRequest) -> tuple[str, str]:
    items = ",\n    ".join(f'"Strategy {i} text ..."' for i in range(1, request.n_strategies + 1))
    stock = request.stock_summary if request.HasField("stock_summary") else ""
    system = (
        TEMPLATE.replace("{{STOCK_SECTION}}", STOCK_SECTION.replace("{{STOCK_SUMMARY}}", stock) if stock else "")
        .replace("{{STOCK_CONSTRAINT_SENTENCE}}", STOCK_SENTENCE if stock else "")
        .replace("{{N_STRATEGIES}}", str(request.n_strategies))
        .replace("{{EXAMPLE_ITEMS}}", items)
    )
    user = f"TARGET MOLECULE SMILES: {request.smiles}"
    if request.HasField("starting_material"):
        user += (f"\nSTARTING MATERIAL (your strategies must use this compound — include this SMILES verbatim "
                 f"in your strategy text): {request.starting_material}")
    if request.HasField("human_guidance"):
        user += f"\nADDITIONAL GUIDANCE: {request.human_guidance}"
    return system, user


def run(request: GenerateStrategiesRequest, ask: Callable[[str, str], str],
        sleep: Callable[[float], None]) -> GenerateStrategiesResponse:
    system, user = render(request)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return parse(ask(system, user), request.n_strategies)
        except Exception:
            if attempt == ATTEMPTS:
                raise
            sleep(BACKOFF_S)
    raise AssertionError("unreachable")


def parse(text: str, n_strategies: int) -> GenerateStrategiesResponse:
    """The reply's `strategies`, capped at what was asked for; fewer is not an error, as today."""
    strategies = parse_llm_json(text).get("strategies") or []
    return GenerateStrategiesResponse(strategies=[str(s) for s in strategies[:n_strategies]])
