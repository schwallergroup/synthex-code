from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ValidateRouteRequest(_message.Message):
    __slots__ = ("target_smiles", "user_constraint", "rendered_plan_yaml")
    TARGET_SMILES_FIELD_NUMBER: _ClassVar[int]
    USER_CONSTRAINT_FIELD_NUMBER: _ClassVar[int]
    RENDERED_PLAN_YAML_FIELD_NUMBER: _ClassVar[int]
    target_smiles: str
    user_constraint: str
    rendered_plan_yaml: str
    def __init__(self, target_smiles: _Optional[str] = ..., user_constraint: _Optional[str] = ..., rendered_plan_yaml: _Optional[str] = ...) -> None: ...

class StepFeedback(_message.Message):
    __slots__ = ("step_id_str", "step_id_int", "severity", "feedback")
    STEP_ID_STR_FIELD_NUMBER: _ClassVar[int]
    STEP_ID_INT_FIELD_NUMBER: _ClassVar[int]
    SEVERITY_FIELD_NUMBER: _ClassVar[int]
    FEEDBACK_FIELD_NUMBER: _ClassVar[int]
    step_id_str: str
    step_id_int: int
    severity: str
    feedback: str
    def __init__(self, step_id_str: _Optional[str] = ..., step_id_int: _Optional[int] = ..., severity: _Optional[str] = ..., feedback: _Optional[str] = ...) -> None: ...

class StepFeedbackList(_message.Message):
    __slots__ = ("steps",)
    STEPS_FIELD_NUMBER: _ClassVar[int]
    steps: _containers.RepeatedCompositeFieldContainer[StepFeedback]
    def __init__(self, steps: _Optional[_Iterable[_Union[StepFeedback, _Mapping]]] = ...) -> None: ...

class ValidateRouteResponse(_message.Message):
    __slots__ = ("is_satisfactory", "overall_feedback", "problematic_steps")
    IS_SATISFACTORY_FIELD_NUMBER: _ClassVar[int]
    OVERALL_FEEDBACK_FIELD_NUMBER: _ClassVar[int]
    PROBLEMATIC_STEPS_FIELD_NUMBER: _ClassVar[int]
    is_satisfactory: bool
    overall_feedback: str
    problematic_steps: StepFeedbackList
    def __init__(self, is_satisfactory: _Optional[bool] = ..., overall_feedback: _Optional[str] = ..., problematic_steps: _Optional[_Union[StepFeedbackList, _Mapping]] = ...) -> None: ...
