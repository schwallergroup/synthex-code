from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class GenerateStrategiesRequest(_message.Message):
    __slots__ = ("smiles", "n_strategies", "stock_summary", "starting_material", "human_guidance")
    SMILES_FIELD_NUMBER: _ClassVar[int]
    N_STRATEGIES_FIELD_NUMBER: _ClassVar[int]
    STOCK_SUMMARY_FIELD_NUMBER: _ClassVar[int]
    STARTING_MATERIAL_FIELD_NUMBER: _ClassVar[int]
    HUMAN_GUIDANCE_FIELD_NUMBER: _ClassVar[int]
    smiles: str
    n_strategies: int
    stock_summary: str
    starting_material: str
    human_guidance: str
    def __init__(self, smiles: _Optional[str] = ..., n_strategies: _Optional[int] = ..., stock_summary: _Optional[str] = ..., starting_material: _Optional[str] = ..., human_guidance: _Optional[str] = ...) -> None: ...

class GenerateStrategiesResponse(_message.Message):
    __slots__ = ("strategies",)
    STRATEGIES_FIELD_NUMBER: _ClassVar[int]
    strategies: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, strategies: _Optional[_Iterable[str]] = ...) -> None: ...
