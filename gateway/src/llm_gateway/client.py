"""What the gateway needs from a model provider.

``generate`` serves the single-turn tasks; ``turn`` the editor, one turn of a
conversation with tools. The conversation is provider-neutral; each client turns
it into its own messages, and hands back its own model turn (``content``) to be
sent back unchanged.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Optional, Protocol, Union


class ApiError(Exception):
    """The provider failed after its own retries (genai ServerError / APIError today).

    ``kind`` is the provider's error type name; the tasks put it into the texts
    the original built from ``type(exc).__name__``.
    """

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind


@dataclass(frozen=True)
class Usage:
    """What a call billed, as the provider counted it.

    ``prompt`` is the whole input including ``cached``; ``thoughts`` are the
    billed thinking tokens, which every provider bills as output. ``cost_usd``
    is set only where the provider prices the call itself (OpenRouter does);
    elsewhere it stays None and the rate card prices it.
    """
    prompt: int = 0
    cached: int = 0
    completion: int = 0
    thoughts: int = 0
    total: int = 0
    cost_usd: Optional[float] = None


@dataclass(frozen=True)
class Reply:
    text: str
    thoughts: str = ""
    usage: Optional[Usage] = None


@dataclass(frozen=True)
class UserText:
    text: str


@dataclass(frozen=True)
class ModelTurn:
    content: bytes  # the provider's own turn, as the client returned it


@dataclass(frozen=True)
class ToolResults:
    results: tuple[tuple[str, dict[str, str]], ...]  # (tool name, {"result": …} or {"error": …}), in call order


Message = Union[UserText, ModelTurn, ToolResults]


@dataclass(frozen=True)
class TurnReply:
    content: Optional[bytes]
    text: str
    thoughts: str
    calls: tuple[tuple[str, dict[str, Any]], ...]  # (tool name, args)
    usage: Optional[Usage] = None


class Client(Protocol):
    model: str

    def generate(self, system: str, user: str) -> Union[str, Reply]:
        """The reply. Raises ApiError when the provider fails."""
        ...


class TurnClient(Client, Protocol):
    def turn(self, system: str, conversation: list[Message], tools: list[dict[str, Any]]) -> TurnReply:
        """One editor turn. ``tools`` are declared as google-genai Tools (dumped JSON)."""
        ...


def serialize_output(text: str, calls: tuple[tuple[str, dict[str, Any]], ...] = (), thoughts: str = "") -> str:
    """The original's _serialize_output: what a model call's raw output is logged as."""
    parts = [f"[thoughts] {thoughts}"] if thoughts else []
    if text:
        parts.append(text)
    parts += [f"[function_call {name}] {json.dumps(args, ensure_ascii=False)}" for name, args in calls]
    return "\n".join(parts)
