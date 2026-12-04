"""llm_gateway over gRPC: one RPC, Gateway.Run, on a thread pool.

A task that raises (e.g. the planner's third parse failure) becomes an INTERNAL
status whose details are "Type: message"; tree_builder raises it as in-process.
"""
from __future__ import annotations

from concurrent import futures
from typing import Protocol

import grpc
from synthex_schema import gateway_pb2_grpc
from synthex_schema.gateway_pb2 import TaskRequest, TaskResponse
from synthex_schema.transport import CHANNEL_OPTIONS


class Runs(Protocol):
    def run(self, request: TaskRequest) -> TaskResponse: ...


class Servicer(gateway_pb2_grpc.GatewayServicer):
    def __init__(self, gateway: Runs) -> None:
        self.gateway = gateway

    def Run(self, request: TaskRequest, context: grpc.ServicerContext) -> TaskResponse:
        try:
            return self.gateway.run(request)
        except Exception as exc:
            context.abort(grpc.StatusCode.INTERNAL, f"{type(exc).__name__}: {exc}")


def serve(gateway: Runs, address: str, workers: int = 8) -> tuple[grpc.Server, int]:
    """Start serving ``gateway`` on ``address`` ("host:0" picks a free port); the server and its port."""
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=workers), options=CHANNEL_OPTIONS)
    gateway_pb2_grpc.add_GatewayServicer_to_server(Servicer(gateway), server)
    port = server.add_insecure_port(address)
    server.start()
    return server, port
