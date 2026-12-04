"""Which client serves which task, from today's config file.

Each task reads its config block, with the original's defaults for the
keys it leaves out. Tasks sharing a block share one client, as codegen, critic
and fallback share the expansion policy's client today. A task whose block is
missing (and has no defaults to stand on) has no client; asking it is an error.
``paper_replication: true`` sends what the original sent, where it differs.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import yaml

from llm_gateway.client import Client

CODEGEN = ("expansion", "llm_code_fallback")
BLOCKS: dict[str, tuple[tuple[str, ...], dict[str, Any]]] = {
    "plan_next_step": (("search", "llm_guidance", "next_step_generator"), {}),
    "generate_ops": (CODEGEN, {"model": "gemini-3.1-pro-preview", "temperature": 0.3, "thinking_level": "high"}),
    "critique_reaction": (CODEGEN, {"model": "gemini-3.1-pro-preview", "temperature": 0.3, "thinking_level": "high"}),
    "fallback_strategy": (CODEGEN, {"model": "gemini-3.1-pro-preview", "temperature": 0.3, "thinking_level": "high"}),
    "elaborate_strategy": (CODEGEN, {"model": "gemini-3.1-pro-preview", "temperature": 0.3, "thinking_level": "high"}),
    "validate_route": (("route_validator",), {"thinking_level": "high"}),
    "edit_route_turn": (("route_editor",), {"model": "gemini-3.1-pro-preview", "temperature": 0.1, "thinking_level": "high"}),
    # The original's generate-strategies CLI held these in the script; a `strategy_generator`
    # block turns the stage on, and these fill in whatever it leaves out.
    "generate_strategies": (("strategy_generator",), {"model": "gemini-3.1-pro-preview", "temperature": 0.7,
                                                      "thinking_level": "high"}),
}
# With paper_replication, as the original: the planner is built from model and temperature
# alone, so it runs at Gemini's default thinking whatever the block says.
REPLICATION_IGNORES = {"plan_next_step": ("thinking_level",)}


def load(path: Path) -> dict[str, Any]:
    """The config file, ${VAR} taken from the environment (an unset one is an error, as today)."""
    text = Path(path).read_text()
    for item in re.findall(r"\$\{.+?\}", text):
        if item[2:-1] not in os.environ:
            raise ValueError(f"'{item[2:-1]}' not in environment variables")
        text = text.replace(item, os.environ[item[2:-1]])
    return yaml.safe_load(text) or {}


def clients(config: dict[str, Any]) -> dict[str, Client]:
    ignored = REPLICATION_IGNORES if config.get("paper_replication") else {}
    made: dict[str, Client] = {}
    out: dict[str, Client] = {}
    for task, (path, defaults) in BLOCKS.items():
        block = _find(config, path)
        # No block, no client: a task nothing configured must not build one (and demand its
        # API key) just to serve a gateway whose other tasks use another provider.
        if block is None and task in ("plan_next_step", "validate_route", "generate_strategies"):
            continue
        block = {k: v for k, v in (block or {}).items() if k not in ignored.get(task, ())}
        key = json.dumps([block, defaults], sort_keys=True)
        if key not in made:
            made[key] = make_client(block, defaults)
        out[task] = made[key]
    return out


def make_client(block: dict[str, Any], defaults: dict[str, Any]) -> Client:
    """One client from a config block: backend googlegenai (default), anthropic / claude, openai or openrouter."""
    backend = str(block.get("backend", "googlegenai")).lower()
    merged = {**defaults, **block}
    model, thinking = merged["model"], merged.get("thinking_level")
    if backend in ("googlegenai", "gemini", "google"):
        from llm_gateway.clients.gemini import GeminiClient

        return GeminiClient(model, float(merged["temperature"]), thinking, bool(merged.get("use_vertex_ai", False)))
    if backend in ("anthropic", "claude"):
        from llm_gateway.clients.claude import ClaudeClient

        return ClaudeClient(model, float(merged["temperature"]), thinking)
    if backend in ("openai", "openrouter"):
        from llm_gateway.clients.openai_chat import OpenAIChatClient

        temperature = block.get("temperature")  # only when the block asks: reasoning models refuse one
        return OpenAIChatClient(model, None if temperature is None else float(temperature), thinking, openrouter=backend == "openrouter")
    raise ValueError(f"unknown backend {backend!r}")


def _find(config: dict[str, Any], path: tuple[str, ...]):
    for key in path:
        if not isinstance(config, dict) or key not in config:
            return None
        config = config[key]
    return config
