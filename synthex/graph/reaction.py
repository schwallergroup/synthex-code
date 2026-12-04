"""Reactions and their instances.

A reaction is one retro step: its ops and texts, never changed. An instance is
one ride on it: a product and its reactants. The search makes one instance per
reaction; variants (R-group series, starting-material swaps) add more, all
sharing the reaction's ops. Ops are in search numbering, as codegen returned them.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from synthex.chem.ops import renumber
from synthex.graph.molecule import UNMAPPED_FROM, Molecule, MoleculeError, make_molecule, map_numbers, new_id


@dataclass(frozen=True)
class Reaction:
    id: str
    ops: list[dict[str, Any]]
    reaction_prompt: Optional[str] = None  # the planner's next_forward_reaction
    strategy: str = ""  # the strategy actually run: elaborated or fallback
    step_rationale: Optional[str] = None  # the planner's next_step_rationale
    reaction_conditions: Optional[str] = None  # codegen's
    # How the search made it. Today: policy_name, llm_model, attempt, reaction_round.
    origin: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Instance:
    id: str
    reaction: str  # reaction id
    product: str  # molecule id
    reactants: tuple[str, ...]  # molecule ids, in executor order


def make_reaction(
    product: Molecule,
    reactants_smiles: str,
    ops: list[dict[str, Any]],
    *,
    reaction_prompt: Optional[str] = None,
    strategy: str = "",
    step_rationale: Optional[str] = None,
    reaction_conditions: Optional[str] = None,
    origin: Optional[dict[str, Any]] = None,
    id: Optional[str] = None,
    issued: Optional[set[int]] = None,
) -> tuple[Reaction, Instance, list[Molecule]]:
    """Build a reaction, its first instance and the precursors.

    Ports ``EditBasedRetroReaction._apply``. ``reactants_smiles`` is codegen's
    output after RDKit canonicalisation, maps
    kept. Raises ``MoleculeError`` if any fragment fails; the search then drops
    the child, as ``_check_child_reaction`` does today.

    Under v2 the ops are rewritten to the numbers the graph gave the atoms this
    reaction introduces, so a reaction's ``operations`` and its
    ``mapped_reaction_smiles`` always name the same atoms. The reply as codegen
    wrote it stays in the call archive and in ops_trace.jsonl.

    ``issued`` (v2 numbering) is every map the graph has handed out, so a new atom
    never takes a number another molecule holds. Codegen labels the
    atoms it introduces itself, from about 101 and counting per step, so those
    labels collide across a route; under v2 a precursor map the product does not
    carry is read as exactly that — a new atom — and numbered afresh. Without
    ``issued`` (v1, the recorded runs) the model's labels are kept, as today.
    """
    reaction_id, instance_id = id or new_id(), new_id()
    taken = map_numbers(product.mapped_smiles)
    keep = taken if issued is not None else None
    if issued is not None:
        taken = set(issued)
    precursors, moved = [], {}
    for fragment in reactants_smiles.split("."):
        found: dict[int, int] = {}
        precursors.append(make_molecule(fragment, taken=taken, depth=product.depth + 1,
                                        made_by=instance_id, keep_maps=keep, renumbered=found))
        for old, new in found.items():
            if moved.setdefault(old, new) != new:
                moved[old] = 0  # one label, two atoms: there is no right answer, so leave it alone
    ops = renumber(ops, {old: new for old, new in moved.items() if new})
    reaction = Reaction(
        id=reaction_id,
        ops=ops,
        reaction_prompt=reaction_prompt,
        strategy=strategy,
        step_rationale=step_rationale,
        reaction_conditions=reaction_conditions,
        origin=dict(origin or {}),
    )
    instance = Instance(instance_id, reaction_id, product.id, tuple(m.id for m in precursors))
    return reaction, instance, precursors


def action_metadata(reaction: Reaction, product: Molecule) -> dict[str, Any]:
    """Today's action metadata, in today's key order (``llm_code_expansion_strategies.py:149``)."""
    return {
        **reaction.origin,
        "reaction_prompt": reaction.reaction_prompt,
        "strategy": reaction.strategy,
        "step_rationale": reaction.step_rationale,
        "operations": reaction.ops,
        "reaction_conditions": reaction.reaction_conditions,
        "mapped_product_smiles": product.mapped_smiles,
    }


def reactants_str(precursors: list[Molecule]) -> str:
    """Today's ``reactants_str`` after ``_apply``: the precursors' mapped SMILES."""
    return ".".join(m.mapped_smiles for m in precursors)
