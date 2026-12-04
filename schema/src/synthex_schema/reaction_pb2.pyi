from synthex_schema import ops_pb2 as _ops_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Molecule(_message.Message):
    __slots__ = ("mapped_smiles",)
    MAPPED_SMILES_FIELD_NUMBER: _ClassVar[int]
    mapped_smiles: str
    def __init__(self, mapped_smiles: _Optional[str] = ...) -> None: ...

class ProductViews(_message.Message):
    __slots__ = ("canonical", "mapped", "random")
    CANONICAL_FIELD_NUMBER: _ClassVar[int]
    MAPPED_FIELD_NUMBER: _ClassVar[int]
    RANDOM_FIELD_NUMBER: _ClassVar[int]
    canonical: str
    mapped: str
    random: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, canonical: _Optional[str] = ..., mapped: _Optional[str] = ..., random: _Optional[_Iterable[str]] = ...) -> None: ...

class FailedAttempt(_message.Message):
    __slots__ = ("ops", "reactants", "exec_error", "critique", "other")
    OPS_FIELD_NUMBER: _ClassVar[int]
    REACTANTS_FIELD_NUMBER: _ClassVar[int]
    EXEC_ERROR_FIELD_NUMBER: _ClassVar[int]
    CRITIQUE_FIELD_NUMBER: _ClassVar[int]
    OTHER_FIELD_NUMBER: _ClassVar[int]
    ops: _ops_pb2.ReactionJSON
    reactants: str
    exec_error: str
    critique: str
    other: str
    def __init__(self, ops: _Optional[_Union[_ops_pb2.ReactionJSON, _Mapping]] = ..., reactants: _Optional[str] = ..., exec_error: _Optional[str] = ..., critique: _Optional[str] = ..., other: _Optional[str] = ...) -> None: ...

class ReactionJSONRequest(_message.Message):
    __slots__ = ("id", "product", "views", "strategy", "previous")
    ID_FIELD_NUMBER: _ClassVar[int]
    PRODUCT_FIELD_NUMBER: _ClassVar[int]
    VIEWS_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_FIELD_NUMBER: _ClassVar[int]
    PREVIOUS_FIELD_NUMBER: _ClassVar[int]
    id: str
    product: Molecule
    views: ProductViews
    strategy: str
    previous: _containers.RepeatedCompositeFieldContainer[FailedAttempt]
    def __init__(self, id: _Optional[str] = ..., product: _Optional[_Union[Molecule, _Mapping]] = ..., views: _Optional[_Union[ProductViews, _Mapping]] = ..., strategy: _Optional[str] = ..., previous: _Optional[_Iterable[_Union[FailedAttempt, _Mapping]]] = ...) -> None: ...

class ReactionJSONResponse(_message.Message):
    __slots__ = ("id", "product", "strategy", "ops", "conditions", "failure", "analysis")
    ID_FIELD_NUMBER: _ClassVar[int]
    PRODUCT_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_FIELD_NUMBER: _ClassVar[int]
    OPS_FIELD_NUMBER: _ClassVar[int]
    CONDITIONS_FIELD_NUMBER: _ClassVar[int]
    FAILURE_FIELD_NUMBER: _ClassVar[int]
    ANALYSIS_FIELD_NUMBER: _ClassVar[int]
    id: str
    product: Molecule
    strategy: str
    ops: _ops_pb2.ReactionJSON
    conditions: str
    failure: str
    analysis: str
    def __init__(self, id: _Optional[str] = ..., product: _Optional[_Union[Molecule, _Mapping]] = ..., strategy: _Optional[str] = ..., ops: _Optional[_Union[_ops_pb2.ReactionJSON, _Mapping]] = ..., conditions: _Optional[str] = ..., failure: _Optional[str] = ..., analysis: _Optional[str] = ...) -> None: ...

class ReactionValidationRequest(_message.Message):
    __slots__ = ("id", "views", "reactants", "accounting", "strategy")
    ID_FIELD_NUMBER: _ClassVar[int]
    VIEWS_FIELD_NUMBER: _ClassVar[int]
    REACTANTS_FIELD_NUMBER: _ClassVar[int]
    ACCOUNTING_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_FIELD_NUMBER: _ClassVar[int]
    id: str
    views: ProductViews
    reactants: str
    accounting: str
    strategy: str
    def __init__(self, id: _Optional[str] = ..., views: _Optional[_Union[ProductViews, _Mapping]] = ..., reactants: _Optional[str] = ..., accounting: _Optional[str] = ..., strategy: _Optional[str] = ...) -> None: ...

class ReactionValidationResponse(_message.Message):
    __slots__ = ("id", "accepted", "reason", "critique")
    ID_FIELD_NUMBER: _ClassVar[int]
    ACCEPTED_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    CRITIQUE_FIELD_NUMBER: _ClassVar[int]
    id: str
    accepted: bool
    reason: str
    critique: str
    def __init__(self, id: _Optional[str] = ..., accepted: _Optional[bool] = ..., reason: _Optional[str] = ..., critique: _Optional[str] = ...) -> None: ...
