from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class PlanningAttempt(_message.Message):
    __slots__ = ("disconnection", "refusal")
    DISCONNECTION_FIELD_NUMBER: _ClassVar[int]
    REFUSAL_FIELD_NUMBER: _ClassVar[int]
    disconnection: str
    refusal: str
    def __init__(self, disconnection: _Optional[str] = ..., refusal: _Optional[str] = ...) -> None: ...

class StockFlags(_message.Message):
    __slots__ = ("in_stock",)
    IN_STOCK_FIELD_NUMBER: _ClassVar[int]
    in_stock: _containers.RepeatedScalarFieldContainer[bool]
    def __init__(self, in_stock: _Optional[_Iterable[bool]] = ...) -> None: ...

class IntList(_message.Message):
    __slots__ = ("values",)
    VALUES_FIELD_NUMBER: _ClassVar[int]
    values: _containers.RepeatedScalarFieldContainer[int]
    def __init__(self, values: _Optional[_Iterable[int]] = ...) -> None: ...

class PlanNextStepRequest(_message.Message):
    __slots__ = ("target_smiles", "user_constraint", "previous_attempts", "previous_reactions", "molecules", "molecules_mapped", "mol_solve_states")
    TARGET_SMILES_FIELD_NUMBER: _ClassVar[int]
    USER_CONSTRAINT_FIELD_NUMBER: _ClassVar[int]
    PREVIOUS_ATTEMPTS_FIELD_NUMBER: _ClassVar[int]
    PREVIOUS_REACTIONS_FIELD_NUMBER: _ClassVar[int]
    MOLECULES_FIELD_NUMBER: _ClassVar[int]
    MOLECULES_MAPPED_FIELD_NUMBER: _ClassVar[int]
    MOL_SOLVE_STATES_FIELD_NUMBER: _ClassVar[int]
    target_smiles: str
    user_constraint: str
    previous_attempts: _containers.RepeatedCompositeFieldContainer[PlanningAttempt]
    previous_reactions: _containers.RepeatedScalarFieldContainer[str]
    molecules: _containers.RepeatedScalarFieldContainer[str]
    molecules_mapped: _containers.RepeatedScalarFieldContainer[str]
    mol_solve_states: StockFlags
    def __init__(self, target_smiles: _Optional[str] = ..., user_constraint: _Optional[str] = ..., previous_attempts: _Optional[_Iterable[_Union[PlanningAttempt, _Mapping]]] = ..., previous_reactions: _Optional[_Iterable[str]] = ..., molecules: _Optional[_Iterable[str]] = ..., molecules_mapped: _Optional[_Iterable[str]] = ..., mol_solve_states: _Optional[_Union[StockFlags, _Mapping]] = ...) -> None: ...

class StrategicStep(_message.Message):
    __slots__ = ("step_number", "step_reaction", "step_description", "step_evaluation", "step_score")
    STEP_NUMBER_FIELD_NUMBER: _ClassVar[int]
    STEP_REACTION_FIELD_NUMBER: _ClassVar[int]
    STEP_DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    STEP_EVALUATION_FIELD_NUMBER: _ClassVar[int]
    STEP_SCORE_FIELD_NUMBER: _ClassVar[int]
    step_number: int
    step_reaction: str
    step_description: str
    step_evaluation: str
    step_score: float
    def __init__(self, step_number: _Optional[int] = ..., step_reaction: _Optional[str] = ..., step_description: _Optional[str] = ..., step_evaluation: _Optional[str] = ..., step_score: _Optional[float] = ...) -> None: ...

class PlanNextStepResponse(_message.Message):
    __slots__ = ("stop", "strategy_overview", "previous_steps", "next_steps", "next_retro_transformation", "next_forward_reaction", "next_step_rationale", "expandable_molecule_index", "reaction_atom_indices", "is_ring_break")
    STOP_FIELD_NUMBER: _ClassVar[int]
    STRATEGY_OVERVIEW_FIELD_NUMBER: _ClassVar[int]
    PREVIOUS_STEPS_FIELD_NUMBER: _ClassVar[int]
    NEXT_STEPS_FIELD_NUMBER: _ClassVar[int]
    NEXT_RETRO_TRANSFORMATION_FIELD_NUMBER: _ClassVar[int]
    NEXT_FORWARD_REACTION_FIELD_NUMBER: _ClassVar[int]
    NEXT_STEP_RATIONALE_FIELD_NUMBER: _ClassVar[int]
    EXPANDABLE_MOLECULE_INDEX_FIELD_NUMBER: _ClassVar[int]
    REACTION_ATOM_INDICES_FIELD_NUMBER: _ClassVar[int]
    IS_RING_BREAK_FIELD_NUMBER: _ClassVar[int]
    stop: bool
    strategy_overview: str
    previous_steps: _containers.RepeatedCompositeFieldContainer[StrategicStep]
    next_steps: _containers.RepeatedCompositeFieldContainer[StrategicStep]
    next_retro_transformation: str
    next_forward_reaction: str
    next_step_rationale: str
    expandable_molecule_index: int
    reaction_atom_indices: IntList
    is_ring_break: bool
    def __init__(self, stop: _Optional[bool] = ..., strategy_overview: _Optional[str] = ..., previous_steps: _Optional[_Iterable[_Union[StrategicStep, _Mapping]]] = ..., next_steps: _Optional[_Iterable[_Union[StrategicStep, _Mapping]]] = ..., next_retro_transformation: _Optional[str] = ..., next_forward_reaction: _Optional[str] = ..., next_step_rationale: _Optional[str] = ..., expandable_molecule_index: _Optional[int] = ..., reaction_atom_indices: _Optional[_Union[IntList, _Mapping]] = ..., is_ring_break: _Optional[bool] = ...) -> None: ...
