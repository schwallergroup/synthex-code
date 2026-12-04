"""The door to llm_gateway: one call, one task.

Implementations: the gateway in-process (local), over gRPC, or a replay of
recorded calls (tests). They all take a TaskRequest and return a TaskResponse.
"""
from __future__ import annotations

from typing import Protocol

from synthex_schema.gateway_pb2 import TaskRequest, TaskResponse


class Gateway(Protocol):
    def run(self, request: TaskRequest) -> TaskResponse: ...
