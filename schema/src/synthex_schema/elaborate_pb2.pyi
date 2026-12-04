from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class ElaborateStrategyRequest(_message.Message):
    __slots__ = ("product_smiles", "reaction_prompt")
    PRODUCT_SMILES_FIELD_NUMBER: _ClassVar[int]
    REACTION_PROMPT_FIELD_NUMBER: _ClassVar[int]
    product_smiles: str
    reaction_prompt: str
    def __init__(self, product_smiles: _Optional[str] = ..., reaction_prompt: _Optional[str] = ...) -> None: ...

class ElaborateStrategyResponse(_message.Message):
    __slots__ = ("strategy",)
    STRATEGY_FIELD_NUMBER: _ClassVar[int]
    strategy: str
    def __init__(self, strategy: _Optional[str] = ...) -> None: ...
