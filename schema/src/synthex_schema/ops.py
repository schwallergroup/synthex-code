"""Op dicts <-> ReactionJSON, exactly.

Each op is written with its keys in the order its message declares them, `op`
first; optional fields keep presence. `set_stereocenter` always writes `stereo`,
null when unset. Ops that do not fit the messages travel as `raw_ops`, as written.
"""
from __future__ import annotations

import json
from typing import Any

from synthex_schema.ops_pb2 import Op, ReactionJSON

_NULLABLE = {("set_stereocenter", "stereo")}  # key always written, value may be null
_INT32 = range(-(2**31), 2**31)


def to_proto(ops: Any, version: str) -> ReactionJSON:
    """``ops`` as the model wrote them (normally a list of dicts)."""
    message = ReactionJSON(version=version)
    if isinstance(ops, list) and all(_fits(op) for op in ops):
        for op in ops:
            _add(message, op)
    else:
        message.raw_ops = json.dumps(ops)
    return message


def from_proto(message: ReactionJSON) -> Any:
    if message.HasField("raw_ops"):
        return json.loads(message.raw_ops)
    return [_to_dict(op) for op in message.ops]


def _fits(op: Any) -> bool:
    if not isinstance(op, dict) or not isinstance(op.get("op"), str):
        return False
    field = Op.DESCRIPTOR.fields_by_name.get(op["op"])
    if field is None or field.containing_oneof is None:
        return False
    fields = field.message_type.fields_by_name
    if any(key not in fields for key in op if key != "op"):
        return False
    for name, f in fields.items():
        if name not in op:
            if not f.has_presence or (op["op"], name) in _NULLABLE:
                return False
            continue
        value = op[name]
        if value is None and (op["op"], name) in _NULLABLE:
            continue
        if f.type == f.TYPE_STRING and not isinstance(value, str):
            return False
        if f.type == f.TYPE_INT32 and not (type(value) is int and value in _INT32):
            return False
    return list(op) == ["op", *[n for n in fields if n in op]]  # keys in declared order


def _add(message: ReactionJSON, op: dict[str, Any]) -> None:
    body = getattr(message.ops.add(), op["op"])
    body.SetInParent()  # marks the op chosen even if every field is zero
    for key, value in op.items():
        if key != "op" and value is not None:
            setattr(body, key, value)


def _to_dict(op: Op) -> dict[str, Any]:
    name = op.WhichOneof("op")
    body = getattr(op, name)
    out: dict[str, Any] = {"op": name}
    for f in body.DESCRIPTOR.fields:
        if f.has_presence and not body.HasField(f.name):
            if (name, f.name) in _NULLABLE:
                out[f.name] = None
            continue
        out[f.name] = getattr(body, f.name)
    return out
