from synthex_schema import editor_pb2 as _editor_pb2
from synthex_schema import elaborate_pb2 as _elaborate_pb2
from synthex_schema import fallback_pb2 as _fallback_pb2
from synthex_schema import planner_pb2 as _planner_pb2
from synthex_schema import reaction_pb2 as _reaction_pb2
from synthex_schema import strategies_pb2 as _strategies_pb2
from synthex_schema import validator_pb2 as _validator_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class TaskRequest(_message.Message):
    __slots__ = ("id", "model", "prompt_set", "plan_next_step", "generate_ops", "critique_reaction", "fallback_strategy", "validate_route", "edit_route_turn", "generate_strategies", "elaborate_strategy")
    ID_FIELD_NUMBER: _ClassVar[int]
    MODEL_FIELD_NUMBER: _ClassVar[int]
    PROMPT_SET_FIELD_NUMBER: _ClassVar[int]
    PLAN_NEXT_STEP_FIELD_NUMBER: _ClassVar[int]
    GENERATE_OPS_FIELD_NUMBER: _ClassVar[int]
    CRITIQUE_REACTION_FIELD_NUMBER: _ClassVar[int]
    FALLBACK_STRATEGY_FIELD_NUMBER: _ClassVar[int]
    VALIDATE_ROUTE_FIELD_NUMBER: _ClassVar[int]
    EDIT_ROUTE_TURN_FIELD_NUMBER: _ClassVar[int]
    GENERATE_STRATEGIES_FIELD_NUMBER: _ClassVar[int]
    ELABORATE_STRATEGY_FIELD_NUMBER: _ClassVar[int]
    id: str
    model: str
    prompt_set: str
    plan_next_step: _planner_pb2.PlanNextStepRequest
    generate_ops: _reaction_pb2.ReactionJSONRequest
    critique_reaction: _reaction_pb2.ReactionValidationRequest
    fallback_strategy: _fallback_pb2.StrategyFallbackRequest
    validate_route: _validator_pb2.ValidateRouteRequest
    edit_route_turn: _editor_pb2.EditRouteTurnRequest
    generate_strategies: _strategies_pb2.GenerateStrategiesRequest
    elaborate_strategy: _elaborate_pb2.ElaborateStrategyRequest
    def __init__(self, id: _Optional[str] = ..., model: _Optional[str] = ..., prompt_set: _Optional[str] = ..., plan_next_step: _Optional[_Union[_planner_pb2.PlanNextStepRequest, _Mapping]] = ..., generate_ops: _Optional[_Union[_reaction_pb2.ReactionJSONRequest, _Mapping]] = ..., critique_reaction: _Optional[_Union[_reaction_pb2.ReactionValidationRequest, _Mapping]] = ..., fallback_strategy: _Optional[_Union[_fallback_pb2.StrategyFallbackRequest, _Mapping]] = ..., validate_route: _Optional[_Union[_validator_pb2.ValidateRouteRequest, _Mapping]] = ..., edit_route_turn: _Optional[_Union[_editor_pb2.EditRouteTurnRequest, _Mapping]] = ..., generate_strategies: _Optional[_Union[_strategies_pb2.GenerateStrategiesRequest, _Mapping]] = ..., elaborate_strategy: _Optional[_Union[_elaborate_pb2.ElaborateStrategyRequest, _Mapping]] = ...) -> None: ...

class Usage(_message.Message):
    __slots__ = ("prompt", "cached", "completion", "thoughts", "total", "cost_usd")
    PROMPT_FIELD_NUMBER: _ClassVar[int]
    CACHED_FIELD_NUMBER: _ClassVar[int]
    COMPLETION_FIELD_NUMBER: _ClassVar[int]
    THOUGHTS_FIELD_NUMBER: _ClassVar[int]
    TOTAL_FIELD_NUMBER: _ClassVar[int]
    COST_USD_FIELD_NUMBER: _ClassVar[int]
    prompt: int
    cached: int
    completion: int
    thoughts: int
    total: int
    cost_usd: float
    def __init__(self, prompt: _Optional[int] = ..., cached: _Optional[int] = ..., completion: _Optional[int] = ..., thoughts: _Optional[int] = ..., total: _Optional[int] = ..., cost_usd: _Optional[float] = ...) -> None: ...

class LlmCall(_message.Message):
    __slots__ = ("model", "system", "user", "output", "elapsed_s", "usage")
    MODEL_FIELD_NUMBER: _ClassVar[int]
    SYSTEM_FIELD_NUMBER: _ClassVar[int]
    USER_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_FIELD_NUMBER: _ClassVar[int]
    ELAPSED_S_FIELD_NUMBER: _ClassVar[int]
    USAGE_FIELD_NUMBER: _ClassVar[int]
    model: str
    system: str
    user: str
    output: str
    elapsed_s: float
    usage: Usage
    def __init__(self, model: _Optional[str] = ..., system: _Optional[str] = ..., user: _Optional[str] = ..., output: _Optional[str] = ..., elapsed_s: _Optional[float] = ..., usage: _Optional[_Union[Usage, _Mapping]] = ...) -> None: ...

class TaskResponse(_message.Message):
    __slots__ = ("id", "model", "calls", "plan_next_step", "generate_ops", "critique_reaction", "fallback_strategy", "validate_route", "edit_route_turn", "generate_strategies", "elaborate_strategy")
    ID_FIELD_NUMBER: _ClassVar[int]
    MODEL_FIELD_NUMBER: _ClassVar[int]
    CALLS_FIELD_NUMBER: _ClassVar[int]
    PLAN_NEXT_STEP_FIELD_NUMBER: _ClassVar[int]
    GENERATE_OPS_FIELD_NUMBER: _ClassVar[int]
    CRITIQUE_REACTION_FIELD_NUMBER: _ClassVar[int]
    FALLBACK_STRATEGY_FIELD_NUMBER: _ClassVar[int]
    VALIDATE_ROUTE_FIELD_NUMBER: _ClassVar[int]
    EDIT_ROUTE_TURN_FIELD_NUMBER: _ClassVar[int]
    GENERATE_STRATEGIES_FIELD_NUMBER: _ClassVar[int]
    ELABORATE_STRATEGY_FIELD_NUMBER: _ClassVar[int]
    id: str
    model: str
    calls: _containers.RepeatedCompositeFieldContainer[LlmCall]
    plan_next_step: _planner_pb2.PlanNextStepResponse
    generate_ops: _reaction_pb2.ReactionJSONResponse
    critique_reaction: _reaction_pb2.ReactionValidationResponse
    fallback_strategy: _fallback_pb2.StrategyFallbackResponse
    validate_route: _validator_pb2.ValidateRouteResponse
    edit_route_turn: _editor_pb2.EditRouteTurnResponse
    generate_strategies: _strategies_pb2.GenerateStrategiesResponse
    elaborate_strategy: _elaborate_pb2.ElaborateStrategyResponse
    def __init__(self, id: _Optional[str] = ..., model: _Optional[str] = ..., calls: _Optional[_Iterable[_Union[LlmCall, _Mapping]]] = ..., plan_next_step: _Optional[_Union[_planner_pb2.PlanNextStepResponse, _Mapping]] = ..., generate_ops: _Optional[_Union[_reaction_pb2.ReactionJSONResponse, _Mapping]] = ..., critique_reaction: _Optional[_Union[_reaction_pb2.ReactionValidationResponse, _Mapping]] = ..., fallback_strategy: _Optional[_Union[_fallback_pb2.StrategyFallbackResponse, _Mapping]] = ..., validate_route: _Optional[_Union[_validator_pb2.ValidateRouteResponse, _Mapping]] = ..., edit_route_turn: _Optional[_Union[_editor_pb2.EditRouteTurnResponse, _Mapping]] = ..., generate_strategies: _Optional[_Union[_strategies_pb2.GenerateStrategiesResponse, _Mapping]] = ..., elaborate_strategy: _Optional[_Union[_elaborate_pb2.ElaborateStrategyResponse, _Mapping]] = ...) -> None: ...
