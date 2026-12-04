"""The editor's tools (google-genai declarations, dumped) as JSON Schema, for the non-Gemini clients.

The original's _schema_to_dict: each parameter keeps its type (lower case) and
description ("" if none); a tool without parameters takes an empty object.
"""
from __future__ import annotations

from typing import Any, Iterator


def json_schema_tools(tools: list[dict[str, Any]]) -> Iterator[tuple[str, str, dict[str, Any]]]:
    """(name, description, parameters schema) per declared function."""
    for tool in tools:
        for fn in tool.get("function_declarations") or []:
            params = fn.get("parameters")
            schema = {"type": "object", "properties": {}, "required": []} if params is None else {
                "type": "object",
                "properties": {name: {"type": (sub.get("type") or "STRING").lower(), "description": sub.get("description") or ""}
                               for name, sub in (params.get("properties") or {}).items()},
                "required": list(params.get("required") or []),
            }
            yield fn["name"], fn.get("description") or "", schema
