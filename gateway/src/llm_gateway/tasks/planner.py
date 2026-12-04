"""PlanNextStep. Ports SynthesisStrategyPlanner.update_strategy_and_propose_next_step_with_search
(strategy_planner.py:320) with its prompt fill and parsing.
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable, Optional

from synthex_schema.planner_pb2 import IntList, PlanNextStepRequest, PlanNextStepResponse
from synthex_schema.planner_pb2 import StrategicStep as StepMessage

from llm_gateway.prompts import load
from llm_gateway.tasks.plan_models import StrategicStep, SynthesisPlanUpdate

TEMPLATE = load("planner.txt")
ATTEMPTS, BACKOFF_S = 3, 5
STOP = re.compile(r"<stop_signal>\s*TRUE\s*</stop_signal>", re.IGNORECASE)
TAGS = ("next_retro_transformation", "next_forward_reaction", "next_step_rationale",
        "expandable_molecule_index", "reaction_atom_indices", "is_ring_break")


def render(request: PlanNextStepRequest) -> tuple[str, str]:
    flags = list(request.mol_solve_states.in_stock) if request.HasField("mol_solve_states") else None
    prompt = (
        TEMPLATE.replace("{{TARGET_MOLECULE}}", request.target_smiles)
        .replace("{{USER_PROMPT}}", request.user_constraint)
        # Empty unless the search refused a disconnection; then one record each,
        # so an untouched run renders "[]" exactly as the original does.
        .replace("{{PREVIOUS_ATTEMPTS}}", json.dumps(
            [{"disconnection": a.disconnection, "refusal": a.refusal} for a in request.previous_attempts], indent=2))
        .replace("{{PREVIOUS_REACTIONS}}", "\n".join(f"{i}. {r}" for i, r in enumerate(request.previous_reactions)))
        .replace("{{CURRENT_MOLECULE_SMILES}}", _numbered(request.molecules, flags))
        .replace("{{CURRENT_MOLECULE_SMILES_MAPPED}}", _numbered(request.molecules_mapped, flags))
    )
    return "", prompt.strip()  # _query_llm: no system prompt, user stripped


def run(request: PlanNextStepRequest, ask: Callable[[str, str], str], sleep: Callable[[float], None]) -> PlanNextStepResponse:
    """Prompt, call and parse, retried as a whole on any error (@retry(attempts=3, backoff=5))."""
    system, user = render(request)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return parse(ask(system, user), request)
        except Exception:
            if attempt == ATTEMPTS:
                raise
            sleep(BACKOFF_S)
    raise AssertionError("unreachable")


def parse(text: str, request: PlanNextStepRequest) -> PlanNextStepResponse:
    if STOP.search(text):
        return PlanNextStepResponse(stop=True)

    plan = _synthesis_plan(text)
    for tag in TAGS:
        plan[tag] = _tag(tag, text)
    plan["expandable_molecule_index"] = int(plan["expandable_molecule_index"]) if plan["expandable_molecule_index"] is not None else None
    plan["reaction_atom_indices"] = json.loads(plan["reaction_atom_indices"]) if plan["reaction_atom_indices"] is not None else None
    plan["is_ring_break"] = (plan["is_ring_break"] or "").lower() == "true"
    plan.update(
        target_smiles=request.target_smiles,
        user_constraint=request.user_constraint,
        previous_reactions=list(request.previous_reactions),
        expandable_molecules=list(request.molecules),
        expandable_molecules_mapped=list(request.molecules_mapped),
        mol_solve_states=list(request.mol_solve_states.in_stock) if request.HasField("mol_solve_states") else None,
        synthesis_context={"target_smiles": request.target_smiles, "user_constraint": request.user_constraint, "previous_attempts": []},
        raw_response=text,
    )
    if not plan.get("next_forward_reaction"):
        raise AssertionError(f"Planner returned no <next_forward_reaction>. Raw response head: {text[:300]!r}")

    update = SynthesisPlanUpdate.model_validate(plan)
    _correct_previous_steps(update, list(request.previous_reactions))
    index = update.expandable_molecule_index
    if index is None or not 0 <= index < len(request.molecules):  # G11
        raise ValueError(f"planner reply names no molecule of {len(request.molecules)}: index {index!r}")
    return _message(update)


def _numbered(molecules, flags: Optional[list[bool]]) -> str:
    if flags is None:
        return "\n".join(f"{i}. {smiles}" for i, smiles in enumerate(molecules))
    assert len(molecules) == len(flags), "Length of molecules and states must match."
    return "\n".join(
        f"{i}. {smiles} - {'[In-stock]' if flag else '[Not in-stock]'}" for i, (smiles, flag) in enumerate(zip(molecules, flags))
    )


def _tag(key: str, text: str) -> Optional[str]:
    match = re.search(rf"<{key}>(.*?)</{key}>", text, re.DOTALL)
    return match.group(1).strip() if match else None


def _synthesis_plan(text: str) -> dict[str, Any]:
    raw = _tag("synthesis_plan", text)
    if raw is None:
        raise ValueError(f"No <synthesis_plan> tag found in planner response. Response head: {text[:300]!r}")
    obj = re.search(r"\{.*\}", raw, re.DOTALL)
    if obj is None:
        raise ValueError(f"<synthesis_plan> tag contains no JSON object. Content head: {raw[:300]!r}")
    try:
        return json.loads(obj.group(0))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Failed to decode <synthesis_plan> JSON: {exc}. Content head: {raw[:300]!r}") from exc


def _correct_previous_steps(update: SynthesisPlanUpdate, previous_reactions: list[str]) -> None:
    """_correct_synthesis_plan: the real reactions over the model's previous steps."""
    if update.previous_steps is not None and len(previous_reactions) == len(update.previous_steps):
        for reaction, step in zip(previous_reactions, update.previous_steps):
            step.step_reaction = reaction
    else:
        update.previous_steps = [StrategicStep(step_number=i + 1, step_reaction=r) for i, r in enumerate(previous_reactions)]


def _message(update: SynthesisPlanUpdate) -> PlanNextStepResponse:
    out = PlanNextStepResponse(
        previous_steps=[_step(s) for s in update.previous_steps],
        next_steps=[_step(s) for s in update.next_steps],
        next_forward_reaction=update.next_forward_reaction,
        is_ring_break=bool(update.is_ring_break),
    )
    for name in ("strategy_overview", "next_retro_transformation", "next_step_rationale", "expandable_molecule_index"):
        value = getattr(update, name)
        if value is not None:
            setattr(out, name, value)
    if update.reaction_atom_indices is not None:
        out.reaction_atom_indices.CopyFrom(IntList(values=update.reaction_atom_indices))
    return out


def _step(step) -> StepMessage:
    return StepMessage(**step.model_dump(exclude_none=True))
