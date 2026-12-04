from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ReactionJSON(_message.Message):
    __slots__ = ("version", "ops", "raw_ops")
    VERSION_FIELD_NUMBER: _ClassVar[int]
    OPS_FIELD_NUMBER: _ClassVar[int]
    RAW_OPS_FIELD_NUMBER: _ClassVar[int]
    version: str
    ops: _containers.RepeatedCompositeFieldContainer[Op]
    raw_ops: str
    def __init__(self, version: _Optional[str] = ..., ops: _Optional[_Iterable[_Union[Op, _Mapping]]] = ..., raw_ops: _Optional[str] = ...) -> None: ...

class Op(_message.Message):
    __slots__ = ("break_bond", "add_bond", "add_group", "set_explicit_h", "set_formal_charge", "set_stereocenter", "set_bond_stereo", "change_bond_order", "change_atom", "remove_group", "invert_stereocenter", "clear_stereocenter")
    BREAK_BOND_FIELD_NUMBER: _ClassVar[int]
    ADD_BOND_FIELD_NUMBER: _ClassVar[int]
    ADD_GROUP_FIELD_NUMBER: _ClassVar[int]
    SET_EXPLICIT_H_FIELD_NUMBER: _ClassVar[int]
    SET_FORMAL_CHARGE_FIELD_NUMBER: _ClassVar[int]
    SET_STEREOCENTER_FIELD_NUMBER: _ClassVar[int]
    SET_BOND_STEREO_FIELD_NUMBER: _ClassVar[int]
    CHANGE_BOND_ORDER_FIELD_NUMBER: _ClassVar[int]
    CHANGE_ATOM_FIELD_NUMBER: _ClassVar[int]
    REMOVE_GROUP_FIELD_NUMBER: _ClassVar[int]
    INVERT_STEREOCENTER_FIELD_NUMBER: _ClassVar[int]
    CLEAR_STEREOCENTER_FIELD_NUMBER: _ClassVar[int]
    break_bond: BreakBond
    add_bond: AddBond
    add_group: AddGroup
    set_explicit_h: SetExplicitH
    set_formal_charge: SetFormalCharge
    set_stereocenter: SetStereocenter
    set_bond_stereo: SetBondStereo
    change_bond_order: ChangeBondOrder
    change_atom: ChangeAtom
    remove_group: RemoveGroup
    invert_stereocenter: InvertStereocenter
    clear_stereocenter: ClearStereocenter
    def __init__(self, break_bond: _Optional[_Union[BreakBond, _Mapping]] = ..., add_bond: _Optional[_Union[AddBond, _Mapping]] = ..., add_group: _Optional[_Union[AddGroup, _Mapping]] = ..., set_explicit_h: _Optional[_Union[SetExplicitH, _Mapping]] = ..., set_formal_charge: _Optional[_Union[SetFormalCharge, _Mapping]] = ..., set_stereocenter: _Optional[_Union[SetStereocenter, _Mapping]] = ..., set_bond_stereo: _Optional[_Union[SetBondStereo, _Mapping]] = ..., change_bond_order: _Optional[_Union[ChangeBondOrder, _Mapping]] = ..., change_atom: _Optional[_Union[ChangeAtom, _Mapping]] = ..., remove_group: _Optional[_Union[RemoveGroup, _Mapping]] = ..., invert_stereocenter: _Optional[_Union[InvertStereocenter, _Mapping]] = ..., clear_stereocenter: _Optional[_Union[ClearStereocenter, _Mapping]] = ...) -> None: ...

class BreakBond(_message.Message):
    __slots__ = ("map_a", "map_b")
    MAP_A_FIELD_NUMBER: _ClassVar[int]
    MAP_B_FIELD_NUMBER: _ClassVar[int]
    map_a: int
    map_b: int
    def __init__(self, map_a: _Optional[int] = ..., map_b: _Optional[int] = ...) -> None: ...

class AddBond(_message.Message):
    __slots__ = ("map_a", "map_b", "order")
    MAP_A_FIELD_NUMBER: _ClassVar[int]
    MAP_B_FIELD_NUMBER: _ClassVar[int]
    ORDER_FIELD_NUMBER: _ClassVar[int]
    map_a: int
    map_b: int
    order: int
    def __init__(self, map_a: _Optional[int] = ..., map_b: _Optional[int] = ..., order: _Optional[int] = ...) -> None: ...

class AddGroup(_message.Message):
    __slots__ = ("map_idx", "fragment_smiles", "order")
    MAP_IDX_FIELD_NUMBER: _ClassVar[int]
    FRAGMENT_SMILES_FIELD_NUMBER: _ClassVar[int]
    ORDER_FIELD_NUMBER: _ClassVar[int]
    map_idx: int
    fragment_smiles: str
    order: int
    def __init__(self, map_idx: _Optional[int] = ..., fragment_smiles: _Optional[str] = ..., order: _Optional[int] = ...) -> None: ...

class SetExplicitH(_message.Message):
    __slots__ = ("map_idx", "n")
    MAP_IDX_FIELD_NUMBER: _ClassVar[int]
    N_FIELD_NUMBER: _ClassVar[int]
    map_idx: int
    n: int
    def __init__(self, map_idx: _Optional[int] = ..., n: _Optional[int] = ...) -> None: ...

class SetFormalCharge(_message.Message):
    __slots__ = ("map_idx", "charge")
    MAP_IDX_FIELD_NUMBER: _ClassVar[int]
    CHARGE_FIELD_NUMBER: _ClassVar[int]
    map_idx: int
    charge: int
    def __init__(self, map_idx: _Optional[int] = ..., charge: _Optional[int] = ...) -> None: ...

class SetStereocenter(_message.Message):
    __slots__ = ("map_idx", "stereo")
    MAP_IDX_FIELD_NUMBER: _ClassVar[int]
    STEREO_FIELD_NUMBER: _ClassVar[int]
    map_idx: int
    stereo: str
    def __init__(self, map_idx: _Optional[int] = ..., stereo: _Optional[str] = ...) -> None: ...

class SetBondStereo(_message.Message):
    __slots__ = ("map_a", "map_b", "stereo", "map_ref_a", "map_ref_b")
    MAP_A_FIELD_NUMBER: _ClassVar[int]
    MAP_B_FIELD_NUMBER: _ClassVar[int]
    STEREO_FIELD_NUMBER: _ClassVar[int]
    MAP_REF_A_FIELD_NUMBER: _ClassVar[int]
    MAP_REF_B_FIELD_NUMBER: _ClassVar[int]
    map_a: int
    map_b: int
    stereo: str
    map_ref_a: int
    map_ref_b: int
    def __init__(self, map_a: _Optional[int] = ..., map_b: _Optional[int] = ..., stereo: _Optional[str] = ..., map_ref_a: _Optional[int] = ..., map_ref_b: _Optional[int] = ...) -> None: ...

class ChangeBondOrder(_message.Message):
    __slots__ = ("map_a", "map_b", "delta")
    MAP_A_FIELD_NUMBER: _ClassVar[int]
    MAP_B_FIELD_NUMBER: _ClassVar[int]
    DELTA_FIELD_NUMBER: _ClassVar[int]
    map_a: int
    map_b: int
    delta: int
    def __init__(self, map_a: _Optional[int] = ..., map_b: _Optional[int] = ..., delta: _Optional[int] = ...) -> None: ...

class ChangeAtom(_message.Message):
    __slots__ = ("map_idx", "symbol")
    MAP_IDX_FIELD_NUMBER: _ClassVar[int]
    SYMBOL_FIELD_NUMBER: _ClassVar[int]
    map_idx: int
    symbol: str
    def __init__(self, map_idx: _Optional[int] = ..., symbol: _Optional[str] = ...) -> None: ...

class RemoveGroup(_message.Message):
    __slots__ = ("map_idx", "map_root_idx")
    MAP_IDX_FIELD_NUMBER: _ClassVar[int]
    MAP_ROOT_IDX_FIELD_NUMBER: _ClassVar[int]
    map_idx: int
    map_root_idx: int
    def __init__(self, map_idx: _Optional[int] = ..., map_root_idx: _Optional[int] = ...) -> None: ...

class InvertStereocenter(_message.Message):
    __slots__ = ("map_idx",)
    MAP_IDX_FIELD_NUMBER: _ClassVar[int]
    map_idx: int
    def __init__(self, map_idx: _Optional[int] = ...) -> None: ...

class ClearStereocenter(_message.Message):
    __slots__ = ("map_idx",)
    MAP_IDX_FIELD_NUMBER: _ClassVar[int]
    map_idx: int
    def __init__(self, map_idx: _Optional[int] = ...) -> None: ...
