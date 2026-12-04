"""GenerateOps. Ports _propose_and_validate_ops' prompt and parsing
(llm_code_expansion_strategies.py:195) and reactionjson.user_prompt. Not retried here:
a failed reply comes back as `failure`, and the codegen loop feeds it to the next attempt.
"""
from __future__ import annotations

import json
from typing import Any, Callable

from synthex_schema.ops import from_proto, to_proto
from synthex_schema.reaction_pb2 import FailedAttempt, ReactionJSONRequest, ReactionJSONResponse

from llm_gateway.client import ApiError
from llm_gateway.prompts import load
from llm_gateway.tasks.jsontext import parse_llm_json

SYSTEM = load("codegen_system.txt")
VERSION = "v2"


def render(request: ReactionJSONRequest) -> tuple[str, str]:
    user = (
        "## Product (multiple representations)\n"
        f"Canonical:   {request.views.canonical}\n"
        f"Atom-mapped: {request.views.mapped}\n\n"
        f"## Reaction Strategy\n{request.strategy}\n\n"
        "Output the operation sequence that applies this disconnection."
    )
    if request.previous:
        head, tail = user.rsplit("\n\n", 1)
        user = f"{head}\n\n{_history(request.previous)}{tail}"
    return SYSTEM, user


def run(request: ReactionJSONRequest, ask: Callable[[str, str], str], sleep: Callable[[float], None]) -> ReactionJSONResponse:
    out = ReactionJSONResponse(id=request.id, product=request.product, strategy=request.strategy)
    try:
        text = ask(*render(request))
    except ApiError as exc:
        out.failure = f"{exc.kind}: {exc}"
        return out
    try:
        parsed = parse_llm_json(text)
        ops = parsed.get("operations", []) or []
        analysis = parsed.get("analysis", "")
        conditions = (parsed.get("reaction_conditions") or "").strip()
    except Exception as exc:
        out.failure = f"JSON parse: {exc}"
        return out
    out.ops.CopyFrom(to_proto(ops, VERSION))
    out.conditions = conditions
    out.analysis = analysis
    return out


def _history(previous) -> str:
    lines: list[str] = []
    for attempt in list(previous)[-3:]:
        ops = _ops(attempt)
        ops_str = json.dumps(ops, indent=4) if ops else "(parse error)"
        lines.append(f"  Operations:\n{ops_str}")
        if attempt.reactants:
            lines.append(f"  Produced (canonical): {attempt.reactants}")
        lines.append(f"  Failure: {failure_text(attempt)}\n")
    return "## Previous Failed Attempts — fix the issues below\n" + "\n".join(lines) + "\n"


def _ops(attempt: FailedAttempt) -> Any:
    return from_proto(attempt.ops) if attempt.HasField("ops") else None


def failure_text(attempt: FailedAttempt) -> str:
    return getattr(attempt, attempt.WhichOneof("failure"))
