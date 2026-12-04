"""The editor: one pass of the turn loop over the edit tools (RouteEditingAgent.edit_plan, route_editor.py:236).

Each turn is one gateway call carrying the conversation so far; the tools
run here. A turn without a tool call gets the nudge (three in a row fail the
pass); submit is refused after a failed call in the same turn or while the plan
does not render; a submit ends the turn, later calls in it are dropped. Every
call passes the guard first; a refusal is the call's error, as a failed
call it blocks submit in that turn.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Protocol

from synthex_schema.editor_pb2 import EditorTurn, EditRouteStart, EditRouteTurnRequest, ToolResponse, ToolResponses
from synthex_schema.gateway_pb2 import TaskRequest

from synthex.edit.feedback import from_dict
from synthex.edit.tools import EditSession
from synthex.guard import Guard, allow_all
from synthex.plan.io import plan_from_yaml, plan_to_yaml
from synthex.plan.render import render_plan
from synthex.services.gateway import Gateway

StockCheck = Callable[[str], bool]


@dataclass
class EditResult:
    edited_plan: dict[str, Any]
    edit_log: str
    turns: int
    tool_calls: list[dict[str, Any]] = field(default_factory=list)  # turn, name, args, ok, result (in full), turn_reasoning


class Editor(Protocol):
    def edit(self, *, target_smiles: str, strategy_prompt: str, feedback: dict[str, Any], plan: dict[str, Any],
             iteration: int, max_edit_iterations: int, history: list[dict[str, Any]],
             snapshots: dict[int, dict[str, Any]]) -> EditResult: ...


class RouteEditingError(RuntimeError):
    pass


class TurnEditor:
    def __init__(self, gateway: Gateway, in_stock: Optional[StockCheck], max_turns: int = 60, guard: Guard = allow_all) -> None:
        self.gateway, self.in_stock, self.max_turns, self.guard = gateway, in_stock, max_turns, guard

    def edit(self, *, target_smiles, strategy_prompt, feedback, plan, iteration, max_edit_iterations, history, snapshots) -> EditResult:
        session = EditSession(plan, self.in_stock, history, snapshots)
        start = EditRouteStart(
            target_smiles=target_smiles,
            strategy_prompt=strategy_prompt or "",
            feedback=from_dict(feedback),
            rendered_plan_yaml=plan_to_yaml(render_plan(plan, self.in_stock, strip_frontier_maps=False)),
            iteration=iteration,
            max_edit_iterations=max_edit_iterations,
        )
        turns: list[EditorTurn] = []
        tool_calls: list[dict[str, Any]] = []
        edit_log, finished, no_call = "", False, 0
        turn = 0
        for turn in range(self.max_turns):
            request = EditRouteTurnRequest(start=start, turns=turns)
            reply = self.gateway.run(TaskRequest(id=uuid.uuid4().hex, edit_route_turn=request)).edit_route_turn
            if reply.HasField("model_content"):
                turns.append(EditorTurn(model_content=reply.model_content))
            if not reply.calls:
                no_call += 1
                if no_call >= 3:
                    raise RouteEditingError("LLM made no tool call 3 turns in a row — likely safety filter or model misconfiguration")
                turns.append(EditorTurn(nudge=True))
                continue
            no_call = 0

            reasoning = (reply.thoughts or reply.text).strip()
            responses, errored = [], False

            def record(name, args, ok, result):
                tool_calls.append({"turn": turn, "name": name, "args": args, "ok": ok, "result": result, "turn_reasoning": reasoning})

            for call in reply.calls:
                name, args = call.name, json.loads(call.args_json or "{}")
                reason = self.guard(name, args)
                if reason is not None:
                    refusal = f"ERROR: refused: {reason}"
                    record(name, args, False, refusal)
                    responses.append(ToolResponse(name=name, error=refusal))
                    errored = True
                    continue
                if name == "submit":
                    refusal = self._refusal(session, errored)
                    if refusal:
                        record(name, args, False, refusal)
                        responses.append(ToolResponse(name=name, error=refusal))
                        continue
                    edit_log = str(args.get("edit_log", "")).strip()
                    record(name, args, True, edit_log)
                    responses.append(ToolResponse(name=name, result="iteration submitted"))
                    finished = True
                    break
                output = session.dispatch(name, args)
                ok = not output.startswith("ERROR")
                errored = errored or not ok
                record(name, args, ok, output)
                responses.append(ToolResponse(name=name, result=output))
            turns.append(EditorTurn(tool_responses=ToolResponses(responses=responses)))
            if finished:
                break

        if not finished:
            raise RouteEditingError(f"agent did not call `submit` within {self.max_turns} turns")
        try:
            edited = plan_from_yaml(session.plan_yaml)
        except Exception as exc:
            raise RouteEditingError(f"final plan YAML did not parse: {exc}") from exc
        try:
            render_plan(edited, self.in_stock)
        except Exception as exc:
            raise RouteEditingError(f"final plan failed validation render: {exc}") from exc
        return EditResult(edited, edit_log, turn + 1, tool_calls)

    @staticmethod
    def _refusal(session: EditSession, errored: bool) -> Optional[str]:
        if errored:
            return ("ERROR: submit refused — an edit_plan call earlier in this turn failed (see its error above). The plan "
                    "is unchanged. Inspect the error, fix the edit, and submit only once your edits have applied cleanly.")
        error = session.render_error()
        if error:
            return (f"ERROR: submit refused — the route does not render: {error}\nFix the remaining issue(s) so the whole "
                    "route renders (use render_plan to check), then submit.")
        return None
