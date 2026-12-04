"""Gemini through google-genai: the original's GoogleGenAIClient, request for request.

600 s per call, 3 tries, no wait between them; thought summaries always asked
for, thinking level pinned when given. A genai API or server error left after
the tries is an ApiError; a timeout a TimeoutError.
"""
from __future__ import annotations

import concurrent.futures
import os
import time
from typing import Any, Optional

from google import genai
from google.genai import errors, types

from llm_gateway.client import ApiError, Message, ModelTurn, Reply, ToolResults, TurnReply, Usage, UserText

TIMEOUT_S, TRIES = 1200, 3
THINKING_LEVELS = {"none": "THINKING_LEVEL_UNSPECIFIED", "minimal": "MINIMAL", "low": "LOW", "medium": "MEDIUM", "high": "HIGH"}


class GeminiClient:
    def __init__(self, model: str, temperature: float = 1.0, thinking_level: Optional[str] = None,
                 use_vertex_ai: bool = False) -> None:
        self.model, self.temperature = model, temperature
        if use_vertex_ai:
            self._client = genai.Client(vertexai=True, project=os.environ.get("GOOGLE_CLOUD_PROJECT"),
                                        location=os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1"))
        else:
            if not os.environ.get("GEMINI_API_KEY"):
                raise RuntimeError("GEMINI_API_KEY environment variable is not set")
            self._client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        level = None if thinking_level is None else THINKING_LEVELS.get(thinking_level.lower(), thinking_level.upper())
        self._thinking = types.ThinkingConfig(thinking_level=level, include_thoughts=True)

    def generate(self, system: str, user: str) -> Reply:
        content, usage = self._send(system, user, None)
        text, thoughts, _ = _split(content)
        return Reply(text, thoughts, usage)

    def turn(self, system: str, conversation: list[Message], tools: list[dict[str, Any]]) -> TurnReply:
        content, usage = self._send(system, [to_content(m) for m in conversation], [types.Tool.model_validate(t) for t in tools])
        text, thoughts, calls = _split(content)
        return TurnReply(dump(content) if content is not None else None, text, thoughts, calls, usage)

    def _send(self, system: str, contents: Any, tools: Optional[list]) -> tuple[Optional[types.Content], Optional[Usage]]:
        config = types.GenerateContentConfig(system_instruction=system, temperature=self.temperature,
                                             thinking_config=self._thinking, tools=tools)
        last: Exception = RuntimeError("no try made")
        for _ in range(TRIES):
            start = time.time()
            try:
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    future = pool.submit(self._client.models.generate_content, model=self.model, contents=contents, config=config)
                    response = future.result(timeout=TIMEOUT_S)
                return (response.candidates[0].content if response.candidates else None), _usage(response)
            except concurrent.futures.TimeoutError:
                last = TimeoutError(f"LLM call timed out after {time.time() - start:.1f}s")
            except Exception as exc:
                last = exc
        if isinstance(last, errors.APIError):
            raise ApiError(type(last).__name__, str(last)) from last
        raise last


def _usage(response) -> Optional[Usage]:
    """genai's own counts. ``prompt_token_count`` already includes the cached part."""
    meta = getattr(response, "usage_metadata", None)
    if meta is None:
        return None
    return Usage(prompt=getattr(meta, "prompt_token_count", 0) or 0,
                 cached=getattr(meta, "cached_content_token_count", 0) or 0,
                 completion=getattr(meta, "candidates_token_count", 0) or 0,
                 thoughts=getattr(meta, "thoughts_token_count", 0) or 0,
                 total=getattr(meta, "total_token_count", 0) or 0)


def to_content(message: Message) -> types.Content:
    if isinstance(message, UserText):
        return types.Content(role="user", parts=[types.Part.from_text(text=message.text)])
    if isinstance(message, ModelTurn):
        return types.Content.model_validate_json(message.content)
    if isinstance(message, ToolResults):
        return types.Content(role="user", parts=[types.Part.from_function_response(name=name, response=payload)
                                                 for name, payload in message.results])
    raise TypeError(message)


def dump(content: types.Content) -> bytes:
    """The model's turn as sent back next time: every field, thought signatures included."""
    return content.model_dump_json(exclude_none=True).encode()


def _split(content: Optional[types.Content]) -> tuple[str, str, tuple]:
    """Answer text, thought summaries and function calls, as the original splits the parts."""
    text, thoughts, calls = [], [], []
    for part in (content.parts if content is not None else None) or []:
        if part.function_call is not None:
            calls.append((part.function_call.name, dict(part.function_call.args or {})))
        if part.text:
            (thoughts if part.thought else text).append(part.text)
    return "".join(text), "".join(thoughts), tuple(calls)
