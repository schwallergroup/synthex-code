"""The one door to the reactionjson executor.

Ops replay in the version that wrote them. Today there is one reactionjson,
the one that wrote the recorded runs (651839f); codegen's ops ran with its v2
vocabulary, Kekulé, which is what `apply` defaults to.
"""
from __future__ import annotations

import re
from copy import deepcopy
from typing import Any, Optional

from reactionjson.executor import execute_ops

# Every op field that names an atom by its map number.
OP_MAP_KEYS = ("map_idx", "map_a", "map_b", "map_root_idx", "map_ref_a", "map_ref_b")
_LABEL = re.compile(r":(\d+)\]")


def apply(ops: Any, mapped_smiles: str, vocabulary: str = "v2") -> tuple[Optional[str], Optional[str]]:
    """(precursors SMILES, None) or (None, the executor's error message)."""
    return execute_ops(ops, mapped_smiles, vocabulary=vocabulary, kekulize=True)


def renumber(ops: Any, mapping: dict[int, int]) -> Any:
    """``ops`` with every reference to a renumbered atom updated, and nothing else changed.

    The graph numbers the atoms a reaction introduces, so the labels codegen
    gave them no longer hold. Both places that name an atom are rewritten: the op
    fields, and the labels inside an ``add_group`` fragment, which later ops in the
    same step refer to. One pass, so a number is never substituted twice.
    """
    if not mapping:
        return ops
    out = deepcopy(ops)
    for op in out:
        if not isinstance(op, dict):
            continue
        for key in OP_MAP_KEYS:
            value = op.get(key)
            if isinstance(value, int) and value in mapping:
                op[key] = mapping[value]
        fragment = op.get("fragment_smiles")
        if isinstance(fragment, str):
            op["fragment_smiles"] = _LABEL.sub(
                lambda m: f":{mapping.get(int(m.group(1)), int(m.group(1)))}]", fragment)
    return out
