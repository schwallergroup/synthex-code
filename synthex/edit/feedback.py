"""Validator verdicts: what blocks, when editing stops, and the dict edit_history.json keeps."""
from __future__ import annotations

from typing import Any, Optional

from synthex_schema.validator_pb2 import ValidateRouteResponse

NON_BLOCKING = {"suggestion", "minor", "non-blocking", "nonblocking", "optional", "nit", "info"}


def is_blocking(step: dict[str, Any]) -> bool:
    """A missing or unknown severity blocks, so the editor is never silently skipped."""
    return (step.get("severity") or "blocking").strip().lower() not in NON_BLOCKING


def is_resolved(feedback: dict[str, Any]) -> bool:
    """RouteFeedback.is_resolved: nothing flagged, or satisfactory with no blocking step."""
    steps = feedback.get("problematic_steps") or []
    return not steps or (bool(feedback.get("is_satisfactory", False)) and not any(is_blocking(s) for s in steps))


def count_blocking(feedback: Optional[dict[str, Any]]) -> Optional[int]:
    if not feedback:
        return None
    return sum(1 for step in feedback.get("problematic_steps") or [] if is_blocking(step))


def to_dict(reply: ValidateRouteResponse) -> dict[str, Any]:
    """RouteFeedback.to_dict(): exclude_none, model field order."""
    out: dict[str, Any] = {"is_satisfactory": reply.is_satisfactory}
    if reply.HasField("overall_feedback"):
        out["overall_feedback"] = reply.overall_feedback
    if reply.HasField("problematic_steps"):
        steps = []
        for step in reply.problematic_steps.steps:
            item: dict[str, Any] = {"step_id": getattr(step, step.WhichOneof("step_id"))}
            if step.HasField("severity"):
                item["severity"] = step.severity
            if step.HasField("feedback"):
                item["feedback"] = step.feedback
            steps.append(item)
        out["problematic_steps"] = steps
    return out


def from_dict(feedback: dict[str, Any]) -> ValidateRouteResponse:
    """The reverse of to_dict, for sending a verdict to the editor."""
    out = ValidateRouteResponse(is_satisfactory=bool(feedback.get("is_satisfactory", False)))
    if feedback.get("overall_feedback") is not None:
        out.overall_feedback = feedback["overall_feedback"]
    if feedback.get("problematic_steps") is not None:
        out.problematic_steps.SetInParent()
        for step in feedback["problematic_steps"]:
            item = out.problematic_steps.steps.add()
            if isinstance(step["step_id"], int):
                item.step_id_int = step["step_id"]
            else:
                item.step_id_str = step["step_id"]
            for key in ("severity", "feedback"):
                if step.get(key) is not None:
                    setattr(item, key, step[key])
    return out
