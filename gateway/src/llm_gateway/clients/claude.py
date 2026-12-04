"""Claude through the anthropic SDK: the original's AnthropicClient.

Single turns are sent as the original sends them: max_tokens 16000, adaptive
thinking with summaries, the effort map, no temperature (the Claude 5 family
rejects it); 600 s per call, 3 tries, 2 s then 4 s between them. Editor turns
send the model's own content blocks back unchanged, thinking and tool_use ids
included; the original dropped thinking and rebuilt ids, which repeats an id when
a turn calls one tool twice. An anthropic API error left after the
tries is an ApiError.
"""
from __future__ import annotations

import concurrent.futures
import json
import os
import time
from typing import Any, Callable, Optional

import anthropic

from llm_gateway.client import ApiError, Message, ModelTurn, Reply, ToolResults, TurnReply, Usage, UserText
from llm_gateway.clients.tools import json_schema_tools

TIMEOUT_S, TRIES, MAX_TOKENS = 600, 3, 16000
EFFORT = {"none": "low", "minimal": "low", "low": "low", "medium": "medium", "high": "high"}


class ClaudeClient:
    def __init__(self, model: str, temperature: float = 1.0, thinking_level: Optional[str] = None,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise RuntimeError("ANTHROPIC_API_KEY environment variable is not set")
        self.model, self.temperature, self.sleep = model, temperature, sleep  # temperature is not sent
        self._client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
        self._effort = None if thinking_level is None else EFFORT.get(thinking_level.lower(), "medium")

    def generate(self, system: str, user: str) -> Reply:
        response = self._send(system, [{"role": "user", "content": user}], None)
        text, thoughts, _, _ = _split(response)
        return Reply(text, thoughts, _usage(response))

    def turn(self, system: str, conversation: list[Message], tools: list[dict[str, Any]]) -> TurnReply:
        response = self._send(system, to_messages(conversation), to_tools(tools))
        text, thoughts, calls, blocks = _split(response)
        return TurnReply(json.dumps(blocks).encode(), text, thoughts, calls, _usage(response))

    def _send(self, system: str, messages: list[dict], tools: Optional[list[dict]]):
        kwargs: dict[str, Any] = {"model": self.model, "max_tokens": MAX_TOKENS, "system": system, "messages": messages,
                                  "thinking": {"type": "adaptive", "display": "summarized"}}
        if self._effort:
            kwargs["output_config"] = {"effort": self._effort}
        if tools:
            kwargs["tools"] = tools
        for attempt in range(1, TRIES + 1):
            try:
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    return pool.submit(self._client.messages.create, **kwargs).result(timeout=TIMEOUT_S)
            except Exception as exc:
                if attempt == TRIES:
                    if isinstance(exc, anthropic.APIError):
                        raise ApiError(type(exc).__name__, str(exc)) from exc
                    raise
                self.sleep(2 ** attempt)
        raise AssertionError("unreachable")


def to_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The original's _to_anthropic_tools, from the genai declarations."""
    return [{"name": name, "description": description, "input_schema": schema}
            for name, description, schema in json_schema_tools(tools)]


def to_messages(conversation: list[Message]) -> list[dict[str, Any]]:
    """Each tool result answers the tool_use at its place in the model turn before it."""
    messages: list[dict[str, Any]] = []
    ids: list[str] = []
    for message in conversation:
        if isinstance(message, UserText):
            messages.append({"role": "user", "content": [{"type": "text", "text": message.text}]})
        elif isinstance(message, ModelTurn):
            blocks = json.loads(message.content)
            ids = [b["id"] for b in blocks if b["type"] == "tool_use"]
            messages.append({"role": "assistant", "content": blocks})
        elif isinstance(message, ToolResults):
            messages.append({"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": tool_id, "content": json.dumps(payload)[:100000]}
                for tool_id, (_, payload) in zip(ids, message.results)]})
        else:
            raise TypeError(message)
    return messages


def _usage(response) -> Optional[Usage]:
    """Anthropic counts cache reads apart from input; ``prompt`` holds both, as elsewhere.

    Thinking is not counted separately: it is already part of output_tokens.
    """
    u = getattr(response, "usage", None)
    if u is None:
        return None
    cached = getattr(u, "cache_read_input_tokens", 0) or 0
    prompt = (getattr(u, "input_tokens", 0) or 0) + cached
    completion = getattr(u, "output_tokens", 0) or 0
    return Usage(prompt=prompt, cached=cached, completion=completion, total=prompt + completion)


def _split(response) -> tuple[str, str, tuple, list[dict]]:
    """Text, thinking, tool calls and the content blocks to send back."""
    blocks = [b.model_dump(mode="json", exclude_none=True) for b in response.content]
    text = "".join(b["text"] for b in blocks if b["type"] == "text")
    thoughts = "".join(b["thinking"] for b in blocks if b["type"] == "thinking")
    calls = tuple((b["name"], b["input"]) for b in blocks if b["type"] == "tool_use")
    return text, thoughts, calls, blocks
