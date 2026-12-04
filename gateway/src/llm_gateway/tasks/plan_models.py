"""The planner reply's validation models, as the original defines them.

Kept in pydantic on purpose: the original validates the parsed reply with
SynthesisPlanUpdate.from_dict, and its rules (unknown keys dropped, lax
coercion such as "1" -> 1, a null list raising) decide which replies are
retried. Re-implementing them by hand would drift.
"""
from __future__ import annotations

from typing import Any, List, Optional

from pydantic import BaseModel


class StrategicStep(BaseModel):
    step_number: int
    step_reaction: Optional[str] = None
    step_description: Optional[str] = None
    step_evaluation: Optional[str] = None
    step_score: Optional[float] = None


class SynthesisContext(BaseModel):
    target_smiles: str
    user_constraint: Optional[str] = None
    previous_attempts: List[Any] = []  # always empty today
    strategy_overview: Optional[str] = None
    step_estimate: Optional[int] = None
    additional_notes: Optional[str] = None


class SynthesisPlanUpdate(BaseModel):
    target_smiles: str
    user_constraint: Optional[str] = None
    expandable_molecules: List[str] = []
    expandable_molecules_mapped: Optional[List[str]] = None
    mol_solve_states: Optional[List[bool]] = None
    previous_reactions: List[str] = []
    synthesis_context: Optional[SynthesisContext] = None
    strategy_overview: Optional[str] = None
    previous_steps: List[StrategicStep] = []
    next_steps: List[StrategicStep] = []
    next_retro_transformation: Optional[str] = None
    next_forward_reaction: Optional[str] = None
    next_step_rationale: Optional[str] = None
    expandable_molecule_index: Optional[int] = None
    reaction_atom_indices: Optional[list[int]] = None
    is_ring_break: Optional[bool] = None
    raw_response: Optional[str] = None
    model_used: Optional[str] = None
