"""OpenAI and OpenRouter through the openai SDK's Chat Completions. New: no counterpart in the original.

Same timeout and tries as the other clients (600 s, 3, then 2 s and 4 s).
thinking_level is sent as OpenAI's reasoning_effort, or OpenRouter's reasoning
effort; temperature only when the config gives one (reasoning models refuse it).
The model's assistant message goes back as returned, with OpenRouter's
reasoning_details (which carry e.g. Gemini's thought signatures).
"""
from __future__ import annotations

import concurrent.futures
import json
import os
import time
from typing import Any, Callable, Optional

import openai

from llm_gateway.client import ApiError, Message, ModelTurn, Reply, ToolResults, TurnReply, Usage, UserText
from llm_gateway.clients.tools import json_schema_tools

TIMEOUT_S, TRIES = 600, 3
EFFORT = {"none": "minimal", "minimal": "minimal", "low": "low", "medium": "medium", "high": "high"}
SENT_BACK = ("role", "content", "tool_calls", "reasoning_details")
OPENROUTER = "https://openrouter.ai/api/v1"


class OpenAIChatClient:
    def __init__(self, model: str, temperature: Optional[float] = None, thinking_level: Optional[str] = None,
                 openrouter: bool = False, sleep: Callable[[float], None] = time.sleep) -> None:
        key = "OPENROUTER_API_KEY" if openrouter else "OPENAI_API_KEY"
        if not os.environ.get(key):
            raise RuntimeError(f"{key} environment variable is not set")
        self.model, self.temperature, self.openrouter, self.sleep = model, temperature, openrouter, sleep
        self._client = openai.OpenAI(api_key=os.environ[key], base_url=OPENROUTER if openrouter else None)
        self._effort = None if thinking_level is None else EFFORT.get(thinking_level.lower(), "medium")

    def generate(self, system: str, user: str) -> Reply:
        response = self._send(_with_system(system, [{"role": "user", "content": user}]), None)
        message = response.choices[0].message
        return Reply(message.content or "", _reasoning(message), _usage(response))

    def turn(self, system: str, conversation: list[Message], tools: list[dict[str, Any]]) -> TurnReply:
        response = self._send(_with_system(system, to_messages(conversation)), to_tools(tools))
        message = response.choices[0].message
        calls = tuple((c.function.name, _arguments(c.function.arguments)) for c in message.tool_calls or ())
        sent_back = {k: v for k, v in message.model_dump(mode="json", exclude_none=True).items() if k in SENT_BACK}
        return TurnReply(json.dumps(sent_back).encode(), message.content or "", _reasoning(message), calls, _usage(response))

    def _send(self, messages: list[dict], tools: Optional[list[dict]]):
        kwargs: dict[str, Any] = {"model": self.model, "messages": messages}
        if self.temperature is not None:
            kwargs["temperature"] = self.temperature
        if self.openrouter:
            # OpenRouter prices the call itself and returns it under usage, but only when asked.
            kwargs["extra_body"] = {"usage": {"include": True}}
            if self._effort:
                kwargs["extra_body"]["reasoning"] = {"effort": self._effort}
        elif self._effort:
            kwargs["reasoning_effort"] = self._effort
        if tools:
            kwargs["tools"] = tools
        for attempt in range(1, TRIES + 1):
            try:
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    response = pool.submit(self._client.chat.completions.create, **kwargs).result(timeout=TIMEOUT_S)
                return response
            except Exception as exc:
                if attempt == TRIES:
                    if isinstance(exc, openai.APIError):
                        raise ApiError(type(exc).__name__, str(exc)) from exc
                    raise
                self.sleep(2 ** attempt)
        raise AssertionError("unreachable")


def to_tools(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"type": "function", "function": {"name": name, "description": description, "parameters": schema}}
            for name, description, schema in json_schema_tools(tools)]


def to_messages(conversation: list[Message]) -> list[dict[str, Any]]:
    """Each tool result answers the tool call at its place in the assistant message before it."""
    messages: list[dict[str, Any]] = []
    ids: list[str] = []
    for message in conversation:
        if isinstance(message, UserText):
            messages.append({"role": "user", "content": message.text})
        elif isinstance(message, ModelTurn):
            assistant = json.loads(message.content)
            ids = [c["id"] for c in assistant.get("tool_calls") or []]
            messages.append(assistant)
        elif isinstance(message, ToolResults):
            messages += [{"role": "tool", "tool_call_id": tool_id, "content": json.dumps(payload)}
                         for tool_id, (_, payload) in zip(ids, message.results)]
        else:
            raise TypeError(message)
    return messages


def _with_system(system: str, messages: list[dict]) -> list[dict]:
    return [{"role": "system", "content": system}, *messages] if system else messages


def _arguments(raw: str) -> dict[str, Any]:
    """The call's arguments; text that is not a JSON object reaches the tool as is, which then reports it."""
    try:
        args = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {"unparsed_arguments": raw}
    return args if isinstance(args, dict) else {"unparsed_arguments": raw}


def _usage(response) -> Optional[Usage]:
    """The API's own counts; OpenRouter adds the call's price in USD and the reasoning tokens."""
    u = getattr(response, "usage", None)
    if u is None:
        return None
    extra = u.model_extra or {}
    cached = ((getattr(u, "prompt_tokens_details", None) and
               getattr(u.prompt_tokens_details, "cached_tokens", 0)) or 0)
    thoughts = ((getattr(u, "completion_tokens_details", None) and
                 getattr(u.completion_tokens_details, "reasoning_tokens", 0)) or 0)
    completion = (getattr(u, "completion_tokens", 0) or 0) - thoughts
    return Usage(prompt=getattr(u, "prompt_tokens", 0) or 0, cached=cached,
                 completion=max(completion, 0), thoughts=thoughts,
                 total=getattr(u, "total_tokens", 0) or 0, cost_usd=extra.get("cost"))


def _reasoning(message) -> str:
    """OpenRouter's reasoning text, when the model returns one; OpenAI's chat API returns none."""
    return (message.model_extra or {}).get("reasoning") or ""
