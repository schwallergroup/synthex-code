"""The gateway: one task request in, its response out, with every model call made."""
from __future__ import annotations

import time
from typing import Callable, Mapping, Union

from synthex_schema.gateway_pb2 import TaskRequest, TaskResponse

from llm_gateway.client import Client, Message, TurnReply, Usage, serialize_output
from llm_gateway.prompt_sets import PromptSets, with_guidance
from llm_gateway.tasks import codegen, critic, editor, elaborate, fallback, planner, strategies, validator

TASKS = {
    "plan_next_step": planner,
    "generate_ops": codegen,
    "critique_reaction": critic,
    "fallback_strategy": fallback,
    "elaborate_strategy": elaborate,
    "validate_route": validator,
    "edit_route_turn": editor,
    "generate_strategies": strategies,
}


class Gateway:
    """``clients``: one client for every task, or one per task name (a config's task -> model map)."""

    def __init__(self, clients: Union[Client, Mapping[str, Client]], sleep: Callable[[float], None] = time.sleep,
                 prompt_sets: PromptSets = PromptSets()) -> None:
        self.clients = clients
        self.sleep = sleep
        self.prompt_sets = prompt_sets

    @property
    def client(self) -> Client:
        """The one client, when the gateway has one for every task."""
        if isinstance(self.clients, Mapping):
            raise AttributeError("this gateway has one client per task")
        return self.clients

    def client_for(self, task: str) -> Client:
        if not isinstance(self.clients, Mapping):
            return self.clients
        if task not in self.clients:
            raise KeyError(f"no model configured for {task}")
        return self.clients[task]

    @staticmethod
    def render(request: TaskRequest, prompt_sets: PromptSets = PromptSets()) -> tuple[str, str]:
        kind = request.WhichOneof("input")
        system, user = TASKS[kind].render(getattr(request, kind))
        return with_guidance(system, prompt_sets.guidance(request.prompt_set, kind)), user

    def run(self, request: TaskRequest) -> TaskResponse:
        kind = request.WhichOneof("input")
        client = self.client_for(kind)
        guidance = self.prompt_sets.guidance(request.prompt_set, kind)
        response = TaskResponse(id=request.id, model=client.model)

        def ask(system: str, user: str) -> str:
            system = with_guidance(system, guidance)
            start = time.monotonic()
            reply = client.generate(system, user)
            text, output = (reply, reply) if isinstance(reply, str) else (reply.text, serialize_output(reply.text, (), reply.thoughts))
            response.calls.add(model=client.model, system=system, user=user, output=output,
                               elapsed_s=time.monotonic() - start, **_usage(getattr(reply, "usage", None)))
            return text

        def turn(system: str, conversation: list[Message], tools: list) -> TurnReply:
            """An editor turn; the call is logged with the first user message (the rest is in the request)."""
            system = with_guidance(system, guidance)
            start = time.monotonic()
            reply = client.turn(system, conversation, tools)
            response.calls.add(model=client.model, system=system, user=conversation[0].text,
                               output=serialize_output(reply.text, reply.calls, reply.thoughts),
                               elapsed_s=time.monotonic() - start, **_usage(reply.usage))
            return reply

        call = turn if kind == "edit_route_turn" else ask
        getattr(response, kind).CopyFrom(TASKS[kind].run(getattr(request, kind), call, self.sleep))
        return response


def _usage(usage: Union[Usage, None]) -> dict:
    """The ``usage`` keyword for the call, or none of it.

    A provider that reports no counts leaves the field unset rather than zeroed:
    a reader can tell "not reported" from "a call that billed nothing", which
    zeroes would hide. Likewise a price only the provider knows.
    """
    if usage is None:
        return {}
    fields = {"prompt": usage.prompt, "cached": usage.cached, "completion": usage.completion,
              "thoughts": usage.thoughts, "total": usage.total}
    if usage.cost_usd is not None:
        fields["cost_usd"] = usage.cost_usd
    return {"usage": fields}
