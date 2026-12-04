"""Map numbers in plans: which atoms a step's ops need, and the renderer's numbering (route_ops/executor.py).

``maps_in`` is ``chem.maps.map_numbers`` under this module's older name.
"""
from __future__ import annotations

import re
from typing import Any, Iterable

from rdkit import Chem

from synthex.chem.maps import UNMAPPED_FROM, map_numbers as maps_in, without_maps
from synthex.chem.ops import OP_MAP_KEYS  # the op vocabulary's own; re-exported for this module's users

# Op fragments are text, not molecules, so this one stays a pattern (`*[S:98]CC[S:99]`).
_FRAGMENT_MAP_RE = re.compile(r":(\d+)")


def strip_maps(mapped: str) -> str:
    """Canonical SMILES of a fresh parse, maps removed; the input if it does not parse."""
    return without_maps(mapped) or mapped


def required_map_ids(ops: Iterable[dict[str, Any]]) -> set[int]:
    """Maps the product must already carry: every map the ops refer to, less those their add_group fragments bring."""
    ops = list(ops)
    referred = {v for op in ops for k in OP_MAP_KEYS if isinstance(v := op.get(k), int) and v > 0}
    introduced = {
        int(m) for op in ops if op.get("op") == "add_group" for m in _FRAGMENT_MAP_RE.findall(op.get("fragment_smiles") or "")
    }
    return referred - introduced


def assign_offset_maps(mol: Chem.Mol, taken: set[int]) -> None:
    """Number unmapped atoms (0 or >= 900) from this fragment's highest map + 1, never reusing one in ``taken``.

    Ports _assign_offset_maps_inplace: the fragment's own maps are reserved too,
    so no later fragment or step is handed one of them.
    """
    existing = {a.GetAtomMapNum() for a in mol.GetAtoms() if 0 < a.GetAtomMapNum() < UNMAPPED_FROM}
    taken |= existing
    offset = max(existing) + 1 if existing else 1
    for atom in mol.GetAtoms():
        if 0 < atom.GetAtomMapNum() < UNMAPPED_FROM:
            continue
        while offset in taken:
            offset += 1
        atom.SetAtomMapNum(offset)
        taken.add(offset)
