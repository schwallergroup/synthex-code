"""The editor's tools over its working plan (_EditSession, route_editor.py:477).

Every output text is the original's, word for word: it is what the model reads.
Tool errors come back as "ERROR: ..." text, never as exceptions.
"""
from __future__ import annotations

from typing import Any, Callable, Optional

from synthex.plan.io import plan_from_yaml, plan_to_yaml
from synthex.plan.render import render_plan

StockCheck = Callable[[str], bool]


class ToolError(Exception):
    """A tool-level failure, shown to the model as ERROR text."""


class EditSession:
    def __init__(self, plan: dict[str, Any], in_stock: Optional[StockCheck], history: list[dict[str, Any]],
                 snapshots: dict[int, dict[str, Any]]) -> None:
        self.plan_yaml = plan_to_yaml(plan)
        self.in_stock = in_stock
        self.history = history or []
        self.snapshots = snapshots or {}

    def dispatch(self, name: str, args: dict[str, Any]) -> str:
        tools = {
            "read_plan": lambda: self.plan_yaml,
            "render_plan": lambda: self._render_plan(args),
            "edit_plan": lambda: self._edit_plan(args),
            "read_edit_history": self._read_edit_history,
            "revert_to": lambda: self._revert_to(args),
        }
        try:
            if name not in tools:
                return f"ERROR: unknown tool {name!r}"
            return tools[name]()
        except ToolError as exc:
            return f"ERROR: {exc}"
        except Exception as exc:
            return f"ERROR: {type(exc).__name__}: {exc}"

    def render_error(self) -> Optional[str]:
        """Why the working plan cannot be submitted, or None."""
        try:
            plan = plan_from_yaml(self.plan_yaml)
        except Exception as exc:
            return f"plan YAML did not parse: {exc}"
        try:
            render_plan(plan, self.in_stock)
        except Exception as exc:
            return str(exc)
        return None

    def _read_edit_history(self) -> str:
        if not self.history:
            return "No prior edit iterations — this is the first pass. Nothing to review or revert to yet."
        lines = ["Edit history so far (oldest first):"]
        for record in self.history:
            steps = (record.get("validator_feedback") or {}).get("problematic_steps") or []
            flagged = ", ".join(f"{s.get('step_id')}({s.get('severity') or 'blocking'})" for s in steps) or "none"
            editor = record.get("editor")
            log = editor.get("edit_log") if isinstance(editor, dict) else None
            tail = f"; edit_log: {log}" if log else "; (no edit this pass)"
            lines.append(f"- iteration {record.get('iter')}: validator flagged [{flagged}]{tail}")
        lines.append(f"Snapshots you can revert_to (by iteration index): {sorted(self.snapshots)} (0 = the original input plan).")
        return "\n".join(lines)

    def _revert_to(self, args: dict[str, Any]) -> str:
        raw = args.get("iteration")
        try:
            it = int(raw)
        except (TypeError, ValueError):
            raise ToolError(f"revert_to `iteration` must be an integer, got {raw!r}")
        if it not in self.snapshots:
            raise ToolError(f"no snapshot for iteration {it}; available: {sorted(self.snapshots)} (0 = the original input plan)")
        plan = self.snapshots[it]
        try:
            rendered = render_plan(plan, self.in_stock)
        except Exception as exc:
            raise ToolError(f"snapshot for iteration {it} no longer renders: {exc}") from exc
        self.plan_yaml = plan_to_yaml(plan)
        return (
            f"OK: working plan reset to the iteration {it} snapshot. Continue editing from here or submit. "
            f"Re-rendered plan below:\n\n```yaml\n{plan_to_yaml(rendered).rstrip()}\n```"
        )

    def _render_plan(self, args: dict[str, Any]) -> str:
        up_to = args.get("up_to")
        if isinstance(up_to, str):  # the schema types it as a string; digits are 1-based step numbers
            up_to = up_to.strip() or None
            if up_to is not None and up_to.isdigit():
                up_to = int(up_to)
        try:
            plan = plan_from_yaml(self.plan_yaml)
        except Exception as exc:
            raise ToolError(f"current plan YAML failed to parse: {exc}") from exc
        try:
            rendered = render_plan(plan, self.in_stock, strip_frontier_maps=bool(args.get("strip_maps", False)), up_to=up_to)
        except Exception as exc:
            raise ToolError(f"render failed: {exc}") from exc
        return plan_to_yaml(rendered)

    def _edit_plan(self, args: dict[str, Any]) -> str:
        old, new = args.get("old_string"), args.get("new_string")
        if not isinstance(old, str) or not isinstance(new, str):
            raise ToolError("edit_plan requires string `old_string` and `new_string`")
        if old == "":
            raise ToolError("edit_plan `old_string` must be non-empty")
        occurrences = self.plan_yaml.count(old)
        if occurrences == 0:
            raise ToolError("edit_plan `old_string` not found in plan — include enough surrounding context to match exactly one place")
        if occurrences > 1:
            raise ToolError(f"edit_plan `old_string` matches {occurrences} places — make it unique by including more surrounding context")
        try:
            candidate = plan_from_yaml(self.plan_yaml.replace(old, new, 1))
        except Exception as exc:
            raise ToolError(f"edit would corrupt YAML structure: {exc}") from exc
        # Re-serialised, not spliced: the buffer stays in the form the model is shown,
        # so a later old_string copied from the display matches.
        self.plan_yaml = plan_to_yaml(candidate)
        try:
            rendered = render_plan(candidate, self.in_stock)
        except Exception as exc:
            return (
                f"OK: replacement applied. NOTE: the route does NOT currently render ({exc}). This is acceptable "
                "mid-sequence if a later edit restores it, but you MUST call render_plan and confirm the whole route "
                "renders before submit — submit is refused while the route does not render."
            )
        return (
            "OK: replacement applied. Re-rendered plan below — inspect frontier mols and route summary to confirm "
            f"the edit is behaving as intended before continuing.\n\n```yaml\n{plan_to_yaml(rendered).rstrip()}\n```"
        )
