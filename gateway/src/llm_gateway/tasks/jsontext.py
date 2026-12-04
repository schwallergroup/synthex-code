"""Reading JSON out of a model reply. Ports _parse_llm_json (llm_expansion_strategies.py:362)."""
from __future__ import annotations

import json
import re
from typing import Any


def parse_llm_json(text: str) -> Any:
    """The first fenced JSON object, else the outermost {...}; raises if none parses."""
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if m:
        return json.loads(m.group(1))
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        return json.loads(m.group(0))
    raise ValueError(f"No JSON found in LLM response: {text[:200]}")
