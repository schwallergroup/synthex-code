"""Atom map numbers on a molecule.

RDKit is asked what each atom carries, rather than the SMILES text being pattern
matched: the graph's promise that a number names one atom rests on this, and
"correct because RDKit says so" is worth more here than the parse it saves.

Both numbering schemes need these — the search's (graph/molecule.py) and the
renderer's (plan/maps.py) — and neither owns them, so they live here.
"""
from __future__ import annotations

from typing import Optional

from rdkit import Chem

# Maps at or above this count as unmapped; add_group tags its anchor with 999.
UNMAPPED_FROM = 900


def without_maps(smiles: str) -> Optional[str]:
    """Canonical SMILES with every map cleared; None if it will not parse.

    Sanitised, unlike ``map_numbers``: the canonical form depends on aromaticity
    perception, so a molecule must be read properly to be named consistently.
    Callers decide what a failure means — the renderer keeps the string it was
    given, the strategy tree treats it as nameless.
    """
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    for atom in mol.GetAtoms():
        atom.SetAtomMapNum(0)
    return Chem.MolToSmiles(mol)


def map_numbers(mapped_smiles: str) -> set[int]:
    """Every non-zero map number the molecule carries; empty if it will not parse.

    Parsed unsanitised: a mapped SMILES may be Kekulé or carry a valence the
    sanitiser rejects, and its map numbers are readable either way.
    """
    mol = Chem.MolFromSmiles(mapped_smiles, sanitize=False)
    if mol is None:
        return set()
    return {atom.GetAtomMapNum() for atom in mol.GetAtoms() if atom.GetAtomMapNum()}
