from synthex_schema import reaction_pb2 as _reaction_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class StrategyFallbackRequest(_message.Message):
    __slots__ = ("product_smiles", "reaction_prompt", "failures")
    PRODUCT_SMILES_FIELD_NUMBER: _ClassVar[int]
    REACTION_PROMPT_FIELD_NUMBER: _ClassVar[int]
    FAILURES_FIELD_NUMBER: _ClassVar[int]
    product_smiles: str
    reaction_prompt: str
    failures: _containers.RepeatedCompositeFieldContainer[_reaction_pb2.FailedAttempt]
    def __init__(self, product_smiles: _Optional[str] = ..., reaction_prompt: _Optional[str] = ..., failures: _Optional[_Iterable[_Union[_reaction_pb2.FailedAttempt, _Mapping]]] = ...) -> None: ...

class StrategyFallbackResponse(_message.Message):
    __slots__ = ("strategy",)
    STRATEGY_FIELD_NUMBER: _ClassVar[int]
    strategy: str
    def __init__(self, strategy: _Optional[str] = ...) -> None: ...
