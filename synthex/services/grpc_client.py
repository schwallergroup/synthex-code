"""The gateway over gRPC. Waits for the server to come up; no deadline,
as a task may take as long as its model calls do."""
from __future__ import annotations

import grpc
from synthex_schema.gateway_pb2 import TaskRequest, TaskResponse
from synthex_schema.gateway_pb2_grpc import GatewayStub
from synthex_schema.transport import CHANNEL_OPTIONS


class GatewayError(RuntimeError):
    """A task that raised inside the gateway: its "Type: message"."""


class GrpcGateway:
    def __init__(self, address: str) -> None:
        self.channel = grpc.insecure_channel(address, options=CHANNEL_OPTIONS)
        self.stub = GatewayStub(self.channel)

    def run(self, request: TaskRequest) -> TaskResponse:
        try:
            return self.stub.Run(request, wait_for_ready=True)
        except grpc.RpcError as err:
            if err.code() == grpc.StatusCode.INTERNAL:
                raise GatewayError(err.details()) from None
            raise
