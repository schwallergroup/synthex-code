"""Every request and reply between tree_builder and llm_gateway, as a status line.

One wrapper round the gateway is enough: the traffic *is* the progress. Nothing
in search/ or edit/ changes, and the lines name the agent as the configs do
(next_step_generator, llm_code_fallback, route_validator, route_editor).

Rounds and attempts are not in the messages, so they are counted from the order
of the calls, which the search makes one at a time: a planner call starts
a node, a fallback call starts a round, each generate_ops is the next attempt.
"""
from __future__ import annotations

from typing import Any, Union

from synthex_schema.gateway_pb2 import TaskRequest, TaskResponse

from synthex.edit.feedback import count_blocking, is_resolved, to_dict
from synthex.services.gateway import Gateway
from synthex.status import NoStatus, Status, short

PLANNER, CODEGEN, CRITIC, FALLBACK, VALIDATOR, EDITOR = (
    "Next Step Generator", "Reaction JSON", "Critic", "Fallback Strategy", "Route Validator", "Route Editor")


class StatusGateway:
    def __init__(self, inner: Gateway, status: Union[Status, NoStatus], max_attempts: int = 3,
                 fallback_rounds: int = 3) -> None:
        self.inner, self.status = inner, status
        self.rounds, self.attempts = 1 + fallback_rounds, max_attempts
        self.planner_calls = self.round = self.attempt = self.turn = 0
        self.depth = 0

    def run(self, request: TaskRequest) -> TaskResponse:
        task = request.WhichOneof("input")
        self._request(task, getattr(request, task))
        response = self.inner.run(request)
        out = response.WhichOneof("output")
        if out is not None:
            self._reply(out, getattr(request, task), getattr(response, out))
        return response

    # -- requests ------------------------------------------------------
    def _request(self, task: str, request: Any) -> None:
        if task == "plan_next_step":
            self.planner_calls += 1
            self.round = self.attempt = 0
            self.depth = len(request.previous_reactions)
            self.status.event(PLANNER, f"call {self.planner_calls}, depth {self.depth}: "
                                       f"{len(request.molecules)} molecules offered",
                              phase="request", call=self.planner_calls, depth=self.depth,
                              molecules=len(request.molecules))
        elif task == "generate_ops":
            self.attempt += 1
            self.status.event(CODEGEN, f"round {self.round + 1}/{self.rounds}, attempt {self.attempt}/{self.attempts} "
                                       f"on {short(request.views.canonical, 60)}",
                              phase="request", round=self.round + 1, attempt=self.attempt,
                              product=request.views.canonical)
        elif task == "elaborate_strategy":
            self.status.event(FALLBACK, f"elaborating the hint on {short(request.product_smiles, 60)}",
                              phase="request", round=self.round + 1)
        elif task == "fallback_strategy":
            self.round += 1
            self.attempt = 0
            self.status.event(FALLBACK, f"round {self.round + 1}/{self.rounds} on {short(request.product_smiles, 60)} "
                                        f"after {len(request.failures)} failed attempts",
                              phase="request", round=self.round + 1, product=request.product_smiles)
        elif task == "validate_route":
            self.status.event(VALIDATOR, f"checking {len(request.rendered_plan_yaml.splitlines())} lines of route",
                              phase="request")
        elif task == "edit_route_turn":
            self.turn = len(request.turns) + 1
            if self.turn == 1:
                self.status.event(EDITOR, f"pass starting at iteration {request.start.iteration}"
                                          f"/{request.start.max_edit_iterations}",
                                  phase="request", iteration=request.start.iteration)

    # -- replies -------------------------------------------------------
    def _reply(self, task: str, request: Any, reply: Any) -> None:
        if task == "plan_next_step":
            if reply.stop:
                self.status.event(PLANNER, f"call {self.planner_calls}: stop", phase="reply", stop=True)
                return
            index = reply.expandable_molecule_index if reply.HasField("expandable_molecule_index") else None
            molecule = request.molecules[index] if index is not None and index < len(request.molecules) else "?"
            self.status.event(PLANNER, f"{short(reply.next_forward_reaction)} on {short(molecule, 60)} "
                                       f"at depth {self.depth} (call {self.planner_calls})",
                              phase="reply", depth=self.depth, call=self.planner_calls,
                              molecule=molecule, reaction=reply.next_forward_reaction)
        elif task == "generate_ops":
            if reply.HasField("failure"):
                self.status.event(CODEGEN, f"attempt {self.attempt} failed: {short(reply.failure)}",
                                  phase="reply", attempt=self.attempt, failure=reply.failure)
            else:
                ops = len(reply.ops.ops) if reply.HasField("ops") else 0
                self.status.event(CODEGEN, f"attempt {self.attempt}: {ops} ops", phase="reply",
                                  attempt=self.attempt, ops=ops)
        elif task == "critique_reaction":
            verdict = "accepted" if reply.accepted else f"rejected: {short(reply.critique or reply.reason)}"
            self.status.event(CRITIC, f"attempt {self.attempt} {verdict}", phase="reply",
                              attempt=self.attempt, accepted=reply.accepted)
        elif task == "elaborate_strategy":
            self.status.event(FALLBACK, f"strategy: {short(reply.strategy)}", phase="reply",
                              round=self.round + 1)
        elif task == "fallback_strategy":
            self.status.event(FALLBACK, f"new strategy: {short(reply.strategy)}", phase="reply",
                              round=self.round + 1)
        elif task == "validate_route":
            # The pipeline's own rules, so the log cannot disagree with what the edit loop does.
            feedback = to_dict(reply)
            problems = len(feedback.get("problematic_steps") or [])
            blocking = count_blocking(feedback) or 0
            verdict = "resolved" if is_resolved(feedback) else f"{problems} problems flagged"
            self.status.event(VALIDATOR, f"{verdict} ({blocking} blocking)", phase="reply",
                              satisfactory=reply.is_satisfactory, problems=problems, blocking=blocking)
        elif task == "edit_route_turn":
            names = [call.name for call in reply.calls]
            did = ", ".join(names) if names else "no tool call"
            self.status.event(EDITOR, f"turn {self.turn}: {did}", phase="reply", turn=self.turn, tools=names)
