"""calls.jsonl: one line per gateway call, written by tree_builder.

Each line holds the task, the request input, the response output and every
model call made for it (prompt and raw reply), so a run can be audited and
replayed. It is written to every path given: the run's folder (where the replay
transport reads it back) and the log archive.

Fields at their default are written out too, so every record carries every
field: an empty system prompt is a fact about the task (the planner sends none),
not something for a reader of the archive to infer from a missing key.
"""
from __future__ import annotations

import json
from pathlib import Path

from google.protobuf.json_format import MessageToDict as _to_dict
from synthex_schema.gateway_pb2 import TaskRequest, TaskResponse

from synthex.services.gateway import Gateway


def _dict(message) -> dict:
    return _to_dict(message, always_print_fields_with_no_presence=True)


class RecordingGateway:
    def __init__(self, inner: Gateway, *files: Path) -> None:
        self.inner, self.files = inner, files
        for file in files:
            file.parent.mkdir(parents=True, exist_ok=True)

    def run(self, request: TaskRequest) -> TaskResponse:
        response = self.inner.run(request)
        task = request.WhichOneof("input")
        line = {
            "id": request.id,
            "task": task,
            **({"prompt_set": request.prompt_set} if request.HasField("prompt_set") else {}),
            "input": _dict(getattr(request, task)),
            "output": _dict(getattr(response, response.WhichOneof("output"))) if response.WhichOneof("output") else None,
            "model": response.model,
            "calls": [_dict(call) for call in response.calls],
        }
        for file in self.files:
            with file.open("a") as fh:
                fh.write(json.dumps(line) + "\n")
        return response
