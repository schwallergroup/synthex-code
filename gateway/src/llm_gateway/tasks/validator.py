"""ValidateRoute. Ports RouteValidator.validate_route (strategy_validator.py:59): one
prompt, no system prompt, the <feedback> JSON validated as RouteFeedback, all retried 3 times.
"""
from __future__ import annotations

import json
import re
from typing import Callable, List, Optional, Union

from pydantic import BaseModel
from synthex_schema.validator_pb2 import StepFeedback as StepMessage
from synthex_schema.validator_pb2 import StepFeedbackList, ValidateRouteRequest, ValidateRouteResponse

from llm_gateway.prompts import load

TEMPLATE = load("validator.txt")
ATTEMPTS, BACKOFF_S = 3, 5


class StepFeedback(BaseModel):  # agent_search/schema.py
    step_id: Union[str, int]
    severity: Optional[str] = None
    feedback: Optional[str] = None


class RouteFeedback(BaseModel):
    is_satisfactory: bool = False
    overall_feedback: Optional[str] = None
    problematic_steps: Optional[List[StepFeedback]] = None


def render(request: ValidateRouteRequest) -> tuple[str, str]:
    prompt = (
        TEMPLATE.replace("{{TARGET_MOLECULE}}", request.target_smiles)
        .replace("{{USER_STRATEGY}}", request.user_constraint)
        .replace("{{RENDERED_ROUTE}}", request.rendered_plan_yaml)
    )
    return "", prompt.strip()


def run(request: ValidateRouteRequest, ask: Callable[[str, str], str], sleep: Callable[[float], None]) -> ValidateRouteResponse:
    system, user = render(request)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return parse(ask(system, user))
        except Exception:
            if attempt == ATTEMPTS:
                raise
            sleep(BACKOFF_S)
    raise AssertionError("unreachable")


def parse(text: str) -> ValidateRouteResponse:
    match = re.search(r"<feedback>(.*?)</feedback>", text, re.DOTALL)
    if not match:
        raise ValueError("LLM response does not contain valid <feedback>...</feedback> tags.")
    feedback = RouteFeedback.model_validate(json.loads(match.group(1).strip()))
    out = ValidateRouteResponse(is_satisfactory=feedback.is_satisfactory)
    if feedback.overall_feedback is not None:
        out.overall_feedback = feedback.overall_feedback
    if feedback.problematic_steps is not None:
        out.problematic_steps.CopyFrom(StepFeedbackList(steps=[_step(s) for s in feedback.problematic_steps]))
    return out


def to_json(reply: ValidateRouteResponse) -> str:
    """The feedback as the editor reads it: json.dumps(RouteFeedback.to_dict(), indent=2)."""
    steps = None
    if reply.HasField("problematic_steps"):
        steps = [StepFeedback(step_id=getattr(s, s.WhichOneof("step_id")),
                              severity=s.severity if s.HasField("severity") else None,
                              feedback=s.feedback if s.HasField("feedback") else None)
                 for s in reply.problematic_steps.steps]
    feedback = RouteFeedback(is_satisfactory=reply.is_satisfactory,
                             overall_feedback=reply.overall_feedback if reply.HasField("overall_feedback") else None,
                             problematic_steps=steps)
    return json.dumps(feedback.model_dump(exclude_none=True), indent=2)


def _step(step: StepFeedback) -> StepMessage:
    out = StepMessage()
    if isinstance(step.step_id, int):
        out.step_id_int = step.step_id
    else:
        out.step_id_str = step.step_id
    if step.severity is not None:
        out.severity = step.severity
    if step.feedback is not None:
        out.feedback = step.feedback
    return out
