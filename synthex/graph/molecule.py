"""Molecule nodes: one occurrence of a molecule in the graph.

A copy of the same molecule on another branch is another ``Molecule``, with its
own id and map numbers. Map numbers are in search numbering: under
v2 unique across the graph, under v1 (the recorded runs) only along one lineage.

``make_molecule`` ports ``TreeMolecule`` step for step, so the stored strings
match today's. Each field is computed once, here; nothing else needs RDKit to
read a molecule back. Being the root is a graph fact: ``made_by`` is None.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Optional

from rdkit import Chem
from rdkit.Chem import AllChem

from synthex.chem.maps import UNMAPPED_FROM, map_numbers  # re-exported: this module's callers use both

__all__ = ["UNMAPPED_FROM", "Molecule", "MoleculeError", "make_molecule", "map_numbers", "new_id"]


class MoleculeError(ValueError):
    """A SMILES that cannot be parsed or sanitised."""


@dataclass(frozen=True)
class Molecule:
    id: str
    smiles: str  # canonical, no maps
    mapped_smiles: str  # search numbering
    inchi_key: str
    depth: int = 0  # the original's ``transform``
    made_by: Optional[str] = None  # id of the instance that made it; None for the root


def new_id() -> str:
    return uuid.uuid4().hex


def make_molecule(
    smiles: str,
    *,
    taken: Optional[set[int]] = None,
    depth: int = 0,
    made_by: Optional[str] = None,
    id: Optional[str] = None,
    keep_maps: Optional[set[int]] = None,
    renumbered: Optional[dict[int, int]] = None,
) -> Molecule:
    """The root (no ``taken``) or a reactant of the instance ``made_by``.

    Ports ``TreeMolecule`` (``mol.py:270``). ``taken`` holds every map number
    the reaction may not hand out; new numbers are added to it, so siblings
    sharing it never collide. For a target without maps, numbering with
    ``taken`` empty gives 1...N in atom order, as ``_set_atom_mappings`` does.
    """
    mol = Chem.MolFromSmiles(smiles, sanitize=False)
    if mol is None:
        raise MoleculeError(f"cannot parse SMILES: {smiles}")
    try:
        AllChem.SanitizeMol(mol)
    except Exception as err:  # RDKit raises several types here
        raise MoleculeError(f"cannot sanitise SMILES: {smiles}") from err

    _number_new_atoms(mol, set() if taken is None else taken, keep_maps, renumbered)
    mapped_smiles = Chem.MolToSmiles(mol)

    for atom in mol.GetAtoms():
        atom.SetAtomMapNum(0)
    smiles = Chem.MolToSmiles(mol)
    inchi_key = Chem.MolToInchiKey(mol)

    return Molecule(
        id=id or new_id(),
        smiles=smiles,
        mapped_smiles=mapped_smiles,
        inchi_key=inchi_key,
        depth=depth,
        made_by=made_by,
    )


def _number_new_atoms(mol: Chem.Mol, taken: set[int], keep_maps: Optional[set[int]] = None,
                      renumbered: Optional[dict[int, int]] = None) -> None:
    """Number atoms with map 0 or >= 900 (or, with ``keep_maps``, any map not in it), skipping ``taken``.

    Ports ``RetroReaction._update_unmapped_atom_num`` (``reaction.py:272``):
    numbering starts above this fragment's own highest map below 900.
    """
    def is_new(atom: Chem.Atom) -> bool:
        number = atom.GetAtomMapNum()
        if number == 0 or number >= UNMAPPED_FROM:
            return True
        return keep_maps is not None and number not in keep_maps

    present = {
        atom.GetAtomMapNum()
        for atom in mol.GetAtoms()
        if 0 < atom.GetAtomMapNum() < UNMAPPED_FROM and not is_new(atom)
    }
    next_map = max(present) + 1 if present else 1
    for atom in mol.GetAtoms():
        if not is_new(atom):
            continue
        while next_map in taken:
            next_map += 1
        was = atom.GetAtomMapNum()
        atom.SetAtomMapNum(next_map)
        # Only a label below 900 can be referred to by an op, so only that is reported.
        if renumbered is not None and 0 < was < UNMAPPED_FROM:
            renumbered[was] = next_map
        taken.add(next_map)