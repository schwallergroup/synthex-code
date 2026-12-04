"""propagate_map_ids: a search route's ops rewritten into the renderer's numbering (route_ops/propagate.py).

The search numbers new atoms per lineage, so one map number can name different
atoms on two branches at once; the renderer numbers across the whole route.
Each step's product is found on the frontier by structure, its search -> global
map is read off its two forms, and its ops are rewritten through that map.

By structure alone, two copies of one molecule on the frontier are taken in
frontier order, so a step on the later copy picks the earlier one and the route
cannot be followed. With
``match_maps`` (v2 numbering runs) the copy carrying the step's own maps is
taken first; v1 runs keep today's match.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Optional

from rdkit import Chem

from synthex.chem.maps import without_maps
from synthex.chem.ops import apply
from synthex.plan.maps import OP_MAP_KEYS, assign_offset_maps, maps_in
from synthex.plan.replay import REPLAY_VOCABULARY


def propagate_map_ids(target: str, steps: list[dict[str, Any]], match_maps: bool = False) -> Optional[list[list[dict[str, Any]]]]:
    """Per step, its ops in renderer numbering; None if the route cannot be followed (the caller keeps the ops)."""
    taken = maps_in(target)
    frontier: list[tuple[str, str]] = [(target, target)]  # (search form, global form)
    rewritten = []
    for step in steps:
        ops = step.get("ops") or []
        mapped_reaction = step.get("mapped_reaction_smiles") or ""
        if ">>" not in mapped_reaction or any(op.get("op") == "__interpolated__" for op in ops):
            return None
        product_search, reactants_search = mapped_reaction.split(">>", 1)
        key = without_maps(product_search)
        if key is None:
            return None
        index = None
        if match_maps:
            mapped = _mapped(product_search)
            index = next((i for i, (s, _) in enumerate(frontier) if _mapped(s) == mapped), None)
        if index is None:
            index = next((i for i, (s, _) in enumerate(frontier) if without_maps(s) == key), None)
        if index is None:
            return None
        search_form, global_form = frontier.pop(index)
        local = _local_map(Chem.MolFromSmiles(search_form), Chem.MolFromSmiles(global_form))
        if local is None:
            return None
        global_ops = _rewrite(ops, local)
        rewritten.append(global_ops)

        reactants, error = apply(global_ops, global_form, vocabulary=REPLAY_VOCABULARY)
        if error:
            return None
        mol = Chem.MolFromSmiles(reactants)
        if mol is None:
            return None
        fragments = Chem.GetMolFrags(mol, asMols=True, sanitizeFrags=True)
        for fragment in fragments:
            assign_offset_maps(fragment, taken)
        paired = _pair(reactants_search, list(fragments))
        if paired is None:
            return None
        frontier.extend(paired)
    return rewritten


def _rewrite(ops: list[dict[str, Any]], search_to_global: dict[int, int]) -> list[dict[str, Any]]:
    out = deepcopy(ops)
    for op in out:
        for key in OP_MAP_KEYS:
            value = op.get(key)
            if isinstance(value, int) and value in search_to_global:
                op[key] = search_to_global[value]
    return out


def _strip(mol: Chem.Mol) -> Chem.Mol:
    """Maps off a parsed molecule, for substructure matching: ``without_maps`` is the
    same idea over strings, and these two are the only forms anything here needs."""
    out = Chem.Mol(mol)
    for atom in out.GetAtoms():
        atom.SetAtomMapNum(0)
    return out


def _mapped(smiles: str) -> Optional[str]:
    mol = Chem.MolFromSmiles(smiles)
    return None if mol is None else Chem.MolToSmiles(mol)


def _local_map(search_mol: Chem.Mol, global_mol: Chem.Mol) -> Optional[dict[int, int]]:
    match = global_mol.GetSubstructMatch(_strip(search_mol))
    if not match:
        return None
    local = {}
    for i, j in enumerate(match):
        s, g = search_mol.GetAtomWithIdx(i).GetAtomMapNum(), global_mol.GetAtomWithIdx(j).GetAtomMapNum()
        if s > 0 and g > 0:
            local[s] = g
    return local


def _pair(search_smiles: str, global_fragments: list[Chem.Mol]) -> Optional[list[tuple[str, str]]]:
    """Each search precursor with its global counterpart, matched by structure, first come first served."""
    search_fragments = Chem.GetMolFrags(Chem.MolFromSmiles(search_smiles), asMols=True, sanitizeFrags=True)
    by_key: dict[str, list[Chem.Mol]] = {}
    for fragment in global_fragments:
        by_key.setdefault(Chem.MolToSmiles(_strip(fragment)), []).append(fragment)
    out = []
    for fragment in search_fragments:
        bucket = by_key.get(Chem.MolToSmiles(_strip(fragment)))
        if not bucket:
            return None
        out.append((Chem.MolToSmiles(fragment), Chem.MolToSmiles(bucket.pop(0))))
    return out
