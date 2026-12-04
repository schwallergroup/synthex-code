"""The gateway a run uses, from run.yml's services.llm_gateway.

transport: replay (a recorded run, no model), local (the gateway in-process)
or grpc (address). Every call is also written to the target's calls.jsonl, and
carries the target's prompt set unless it is base.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from synthex_schema.gateway_pb2 import TaskRequest, TaskResponse

from synthex.services.gateway import Gateway
from synthex.services.record import RecordingGateway


class WithPromptSet:
    def __init__(self, inner: Gateway, name: str) -> None:
        self.inner, self.name = inner, name

    def run(self, request: TaskRequest) -> TaskResponse:
        stamped = TaskRequest()
        stamped.CopyFrom(request)
        stamped.prompt_set = self.name
        return self.inner.run(stamped)


def connect(service: dict[str, Any], idx: str, base: Path, record_to: tuple[Path, ...], prompt_set: str = "base",
            config: Path | None = None) -> Gateway:
    """``config``: the run's config file, whose model blocks the local gateway reads.

    ``record_to``: every path the call record is written to; the first is the
    run's own calls.jsonl, which a replay reads back to resume."""
    transport = service.get("transport", "local")
    if transport == "replay":
        from synthex.services.replay import RecordedRun

        inner: Gateway = RecordedRun(base / service["recording"], idx, made=record_to[0])
    elif transport == "grpc":
        from synthex.services.grpc_client import GrpcGateway

        inner = GrpcGateway(service["address"])
    elif transport == "local":
        from llm_gateway.config import clients, load
        from llm_gateway.gateway import Gateway as LocalGateway
        from llm_gateway.prompt_sets import PromptSets

        inner = LocalGateway(clients(load(config)), prompt_sets=PromptSets([base / d for d in service.get("prompt_sets", [])]))
    else:
        raise ValueError(f"unknown llm_gateway transport {transport!r}")
    recorded = RecordingGateway(inner, *record_to)
    return recorded if prompt_set == "base" else WithPromptSet(recorded, prompt_set)
