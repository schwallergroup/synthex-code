"""A transport that re-runs a recorded run without a model (peer review, tests).

The search tasks and the validator go through the real gateway with the model
played back (every prompt must equal the recorded one); editor turns are rebuilt
from each recorded pass's tool calls (the gateway's editor-turn task needs a
provider SDK). A recording holds gateway/<idx>.json and
edit/<idx>/edit_calls.json.

Each stage runs in its own process, so a replay picks up after the calls the
run has already made: those in its calls.jsonl (model calls for the played-back
tasks, pass starts for the editor).
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Optional

from llm_gateway.clients.playback import PlaybackClient, Recorded
from llm_gateway.gateway import Gateway
from synthex_schema.editor_pb2 import EditRouteTurnResponse, ToolCall
from synthex_schema.gateway_pb2 import TaskRequest, TaskResponse

from synthex.edit.feedback import to_dict


class ReplayMismatch(AssertionError):
    pass


class RecordedFailure(RuntimeError):
    """A recorded editor pass that failed (a timeout, say): the replay fails the same way."""


class RecordedRun:
    def __init__(self, recording: Path, idx: str, made: Optional[Path] = None) -> None:
        search = json.loads((recording / "gateway" / f"{idx}.json").read_text())
        model = next((c["output"].get("model_used") for c in search["calls"]
                      if c["task"] == "planner" and c["output"]), "recorded")
        self.search = Gateway(PlaybackClient(_attempts(search["systems"], search["calls"]), model), sleep=lambda s: None)
        edit_file = recording / "edit" / idx / "edit_calls.json"
        edit = json.loads(edit_file.read_text()) if edit_file.exists() else []
        validator = [Recorded(a["system"], a["user"], a["text"]) for c in edit if c["task"] == "validator" for a in c["llm_calls"]]
        self.validator = Gateway(PlaybackClient(validator, model), sleep=lambda s: None)
        self.passes = [c for c in edit if c["task"] == "editor_pass"]
        self._turn: Optional[_PassReplay] = None
        if made is not None and made.exists():
            self._skip([json.loads(line) for line in made.read_text().splitlines()])

    def _skip(self, lines: list[dict[str, Any]]) -> None:
        for line in lines:
            if line["task"] == "validate_route":
                self.validator.client.used += len(line["calls"])
            elif line["task"] == "edit_route_turn":
                if not line["input"].get("turns"):
                    self.passes.pop(0)
            else:
                self.search.client.used += len(line["calls"])

    def left(self) -> dict[str, int]:
        left = {"search": self.search.client.left(), "validator": self.validator.client.left(), "editor": len(self.passes)}
        return {k: v for k, v in left.items() if v}

    def run(self, request: TaskRequest) -> TaskResponse:
        kind = request.WhichOneof("input")
        if kind == "validate_route":
            return self.validator.run(request)
        if kind == "edit_route_turn":
            turn = request.edit_route_turn
            if not turn.turns:
                if not self.passes:
                    raise ReplayMismatch("no recorded editor pass left")
                self._turn = _PassReplay(self.passes.pop(0), turn.start)
            return TaskResponse(id=request.id, edit_route_turn=self._turn.next())
        return self.search.run(request)


class _PassReplay:
    """One recorded editor pass, turn by turn: each turn's reply is the tool calls recorded for it."""

    def __init__(self, recorded: dict[str, Any], start) -> None:
        inputs = recorded["inputs"]
        ours = (start.target_smiles, start.strategy_prompt, start.iteration, start.max_edit_iterations, to_dict(start.feedback))
        theirs = (inputs["target_smiles"], inputs["strategy_prompt"] or "", inputs["iteration"],
                  inputs["max_edit_iterations"], inputs["feedback"])
        if ours != theirs:
            raise ReplayMismatch(f"editor pass inputs differ:\n  ours:     {ours}\n  recorded: {theirs}")
        if recorded.get("error"):
            raise RecordedFailure(recorded["error"])
        self.by_turn: dict[int, list] = defaultdict(list)
        for call in recorded["output"]["tool_history"]:
            self.by_turn[call["turn"]].append(call)
        self.turn = 0

    def next(self) -> EditRouteTurnResponse:
        calls = self.by_turn.get(self.turn, [])
        self.turn += 1
        return EditRouteTurnResponse(
            thoughts=calls[0]["turn_reasoning"] if calls else "",
            calls=[ToolCall(name=c["name"], args_json=json.dumps(c["args"])) for c in calls],
        )


def _attempts(systems: list[str], calls: list[dict[str, Any]]) -> list[Recorded]:
    return [Recorded(systems[a["system"]], a["user"], a["text"]) for c in calls for a in c["llm_calls"]]
