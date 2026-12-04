"""The check every tool call passes before it runs.

A guard takes a tool's name and arguments and returns why it refuses the call,
or None. The editor sends a refusal back to the model as the call's error; the
fixed search loop has no model to tell, so it raises. Today's runs have no
guard: the default allows every call.
"""
from __future__ import annotations

from typing import Any, Callable, Optional

Guard = Callable[[str, dict[str, Any]], Optional[str]]


class Refused(RuntimeError):
    """A search step the guard refused."""


def allow_all(name: str, args: dict[str, Any]) -> Optional[str]:
    return None


def check(guard: Guard, name: str, args: dict[str, Any]) -> None:
    reason = guard(name, args)
    if reason is not None:
        raise Refused(f"{name}: {reason}")
