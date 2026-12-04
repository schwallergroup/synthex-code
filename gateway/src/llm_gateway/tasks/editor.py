"""EditRouteTurn: one turn of the route editor. The loop and the tools stay in tree_builder.

Ports RouteEditingAgent.edit_plan's messages (route_editor.py:236): the system
prompt, the first user message, the nudge and the tools, verbatim; tool replies
go back as {"result": …} or {"error": …}. No retry here: the client's only.
"""
from __future__ import annotations

import json
from typing import Callable

from synthex_schema.editor_pb2 import EditRouteTurnRequest, EditRouteTurnResponse, ToolCall

from llm_gateway.client import Message, ModelTurn, ToolResults, TurnReply, UserText
from llm_gateway.prompts import load
from llm_gateway.tasks.validator import to_json

SYSTEM = load("editor_system.txt")
TEMPLATE = load("editor_user.txt")
TOOLS = json.loads(load("editor_tools.json"))
NUDGE = ("You did not call any tool. Call read_plan / render_plan / edit_plan to work on the route, "
         "or submit when the flagged problems are addressed.")


def render(request: EditRouteTurnRequest) -> tuple[str, str]:
    start = request.start
    user = (
        TEMPLATE.replace("{{TARGET_SMILES}}", start.target_smiles)
        .replace("{{STRATEGY_PROMPT}}", start.strategy_prompt or "(none provided)")
        .replace("{{FEEDBACK}}", to_json(start.feedback))
        .replace("{{RENDERED_PLAN_YAML}}", start.rendered_plan_yaml.rstrip())
        .replace("{{ITERATION}}", str(start.iteration))
        .replace("{{MAX_EDIT_ITERATIONS}}", str(start.max_edit_iterations))
    )
    return SYSTEM, user


def conversation(request: EditRouteTurnRequest) -> list[Message]:
    messages: list[Message] = [UserText(render(request)[1])]
    for turn in request.turns:
        kind = turn.WhichOneof("turn")
        if kind == "model_content":
            messages.append(ModelTurn(turn.model_content))
        elif kind == "nudge":
            messages.append(UserText(NUDGE))
        else:
            messages.append(ToolResults(tuple((r.name, {r.WhichOneof("payload"): getattr(r, r.WhichOneof("payload"))})
                                              for r in turn.tool_responses.responses)))
    return messages


def run(request: EditRouteTurnRequest, turn: Callable[[str, list[Message], list], TurnReply],
        sleep: Callable[[float], None]) -> EditRouteTurnResponse:
    reply = turn(SYSTEM, conversation(request), TOOLS)
    out = EditRouteTurnResponse(text=reply.text, thoughts=reply.thoughts,
                                calls=[ToolCall(name=name, args_json=json.dumps(args)) for name, args in reply.calls])
    if reply.content is not None:
        out.model_content = reply.content
    return out
