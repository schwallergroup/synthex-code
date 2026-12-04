"""Route versions: what the validator and editor work on.

Versions are in renderer numbering and hold no molecules; a version's
frontier is derived by replay. Nothing here changes once made: an edit is a new
version, a revert is a new version whose parent is the old one, and a verdict
is a record of its own.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Optional

from synthex.graph.molecule import new_id


@dataclass(frozen=True)
class Step:
    id: str
    data: dict[str, Any]  # the step dict exactly as written: id, desc, step_rationale?, reaction_conditions?, ops
    source: Optional[str] = None  # the search reaction it came from; version 0 only


@dataclass(frozen=True)
class ToolCall:
    turn: int
    name: str
    args: dict[str, Any]
    ok: bool
    output: str  # in full; edit_history.json keeps output[:240]
    turn_reasoning: str


@dataclass(frozen=True)
class EditPass:
    """The editor pass that wrote a version."""

    edit_log: str
    turns: int
    tool_calls: tuple[ToolCall, ...]


@dataclass(frozen=True)
class Version:
    number: int  # 0...N, dense: file names are plan.iter_{k}.yaml
    parent: Optional[int]  # the version the editor's buffer started from; None for 0
    target: str
    steps: tuple[str, ...]  # step ids, in order
    made_by: Optional[EditPass] = None


@dataclass(frozen=True)
class Verdict:
    version: int
    attempt_id: str  # iter_{k}
    feedback: dict[str, Any]  # the validator reply as RouteFeedback.to_dict() (exclude_none)


class Versions:
    def __init__(self) -> None:
        self.steps: dict[str, Step] = {}
        self.versions: list[Version] = []
        self.verdicts: list[Verdict] = []

    def __len__(self) -> int:
        return len(self.versions)

    def __getitem__(self, number: int) -> Version:
        return self.versions[number]

    def add(
        self,
        target: str,
        step_dicts: list[dict[str, Any]],
        parent: Optional[int] = None,
        made_by: Optional[EditPass] = None,
        sources: Optional[list[Optional[str]]] = None,
    ) -> Version:
        """Add the next version. A step equal to one of the parent's reuses it."""
        number = len(self.versions)
        if (parent is None) != (number == 0):
            raise ValueError(f"version {number}: only version 0 has no parent")
        sources = sources or [None] * len(step_dicts)

        free = list(self.versions[parent].steps) if parent is not None else []
        step_ids = []
        for data, source in zip(step_dicts, sources):
            match = next((s for s in free if self.steps[s].data == data), None)
            if match is not None:
                free.remove(match)
                step_ids.append(match)
                continue
            step = Step(id=new_id(), data=deepcopy(data), source=source)
            self.steps[step.id] = step
            step_ids.append(step.id)

        version = Version(number, parent, target, tuple(step_ids), made_by)
        self.versions.append(version)
        return version

    def add_verdict(self, version: int, attempt_id: str, feedback: dict[str, Any]) -> Verdict:
        verdict = Verdict(version, attempt_id, deepcopy(feedback))
        self.verdicts.append(verdict)
        return verdict

    def verdict(self, version: int) -> Optional[Verdict]:
        """The verdict on a version, if any. Today a version gets at most one."""
        return next((v for v in reversed(self.verdicts) if v.version == version), None)

    def export(self, number: int) -> dict[str, Any]:
        """The plan dict; plan_to_yaml of it is plan.iter_{number}.yaml byte for byte."""
        version = self.versions[number]
        return {
            "target": version.target,
            "steps": [deepcopy(self.steps[s].data) for s in version.steps],
        }
