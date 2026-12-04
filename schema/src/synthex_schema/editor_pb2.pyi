from synthex_schema import validator_pb2 as _validator_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class EditRouteStart(_message.Message):
    __slots__ = ("target_smiles", "strategy_prompt", "feedback", "rendered_plan_yaml", "iteration", "max_edit_iterations")
    TARGET_SMILES_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_PROMPT_FIELD_NUMBER: _ClassVar[int]
    FEEDBACK_FIELD_NUMBER: _ClassVar[int]
    RENDERED_PLAN_YAML_FIELD_NUMBER: _ClassVar[int]
    ITERATION_FIELD_NUMBER: _ClassVar[int]
    MAX_EDIT_ITERATIONS_FIELD_NUMBER: _ClassVar[int]
    target_smiles: str
    strategy_prompt: str
    feedback: _validator_pb2.ValidateRouteResponse
    rendered_plan_yaml: str
    iteration: int
    max_edit_iterations: int
    def __init__(self, target_smiles: _Optional[str] = ..., strategy_prompt: _Optional[str] = ..., feedback: _Optional[_Union[_validator_pb2.ValidateRouteResponse, _Mapping]] = ..., rendered_plan_yaml: _Optional[str] = ..., iteration: _Optional[int] = ..., max_edit_iterations: _Optional[int] = ...) -> None: ...

class ToolResponse(_message.Message):
    __slots__ = ("name", "result", "error")
    NAME_FIELD_NUMBER: _ClassVar[int]
    RESULT_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    name: str
    result: str
    error: str
    def __init__(self, name: _Optional[str] = ..., result: _Optional[str] = ..., error: _Optional[str] = ...) -> None: ...

class ToolResponses(_message.Message):
    __slots__ = ("responses",)
    RESPONSES_FIELD_NUMBER: _ClassVar[int]
    responses: _containers.RepeatedCompositeFieldContainer[ToolResponse]
    def __init__(self, responses: _Optional[_Iterable[_Union[ToolResponse, _Mapping]]] = ...) -> None: ...

class EditorTurn(_message.Message):
    __slots__ = ("model_content", "nudge", "tool_responses")
    MODEL_CONTENT_FIELD_NUMBER: _ClassVar[int]
    NUDGE_FIELD_NUMBER: _ClassVar[int]
    TOOL_RESPONSES_FIELD_NUMBER: _ClassVar[int]
    model_content: bytes
    nudge: bool
    tool_responses: ToolResponses
    def __init__(self, model_content: _Optional[bytes] = ..., nudge: _Optional[bool] = ..., tool_responses: _Optional[_Union[ToolResponses, _Mapping]] = ...) -> None: ...

class EditRouteTurnRequest(_message.Message):
    __slots__ = ("start", "turns")
    START_FIELD_NUMBER: _ClassVar[int]
    TURNS_FIELD_NUMBER: _ClassVar[int]
    start: EditRouteStart
    turns: _containers.RepeatedCompositeFieldContainer[EditorTurn]
    def __init__(self, start: _Optional[_Union[EditRouteStart, _Mapping]] = ..., turns: _Optional[_Iterable[_Union[EditorTurn, _Mapping]]] = ...) -> None: ...

class ToolCall(_message.Message):
    __slots__ = ("name", "args_json")
    NAME_FIELD_NUMBER: _ClassVar[int]
    ARGS_JSON_FIELD_NUMBER: _ClassVar[int]
    name: str
    args_json: str
    def __init__(self, name: _Optional[str] = ..., args_json: _Optional[str] = ...) -> None: ...

class EditRouteTurnResponse(_message.Message):
    __slots__ = ("model_content", "text", "thoughts", "calls")
    MODEL_CONTENT_FIELD_NUMBER: _ClassVar[int]
    TEXT_FIELD_NUMBER: _ClassVar[int]
    THOUGHTS_FIELD_NUMBER: _ClassVar[int]
    CALLS_FIELD_NUMBER: _ClassVar[int]
    model_content: bytes
    text: str
    thoughts: str
    calls: _containers.RepeatedCompositeFieldContainer[ToolCall]
    def __init__(self, model_content: _Optional[bytes] = ..., text: _Optional[str] = ..., thoughts: _Optional[str] = ..., calls: _Optional[_Iterable[_Union[ToolCall, _Mapping]]] = ...) -> None: ...
