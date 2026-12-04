"""Plans to and from YAML (route_ops/io.py).

Flow style for any dict holding op / smi / in_stock / smiles (ops and frontier
entries, one per line); block style otherwise. The editor's exact-string
edit_plan depends on this canonical form.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

_FLOW_KEYS = {"op", "smi", "in_stock", "smiles"}


class _PlanDumper(yaml.SafeDumper):
    pass


def _represent_dict(dumper: yaml.SafeDumper, data: dict) -> yaml.MappingNode:
    flow = bool(data) and any(k in _FLOW_KEYS for k in data)
    return dumper.represent_mapping("tag:yaml.org,2002:map", data, flow_style=flow)


_PlanDumper.add_representer(dict, _represent_dict)


def plan_to_yaml(plan: dict[str, Any]) -> str:
    return yaml.dump(plan, Dumper=_PlanDumper, sort_keys=False, allow_unicode=True, width=200, default_flow_style=False)


def plan_from_yaml(text: str) -> dict[str, Any]:
    return yaml.safe_load(text)


def save_plan(plan: dict[str, Any], path: Path) -> None:
    """YAML; a .json suffix writes JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan, indent=2) if path.suffix.lower() == ".json" else plan_to_yaml(plan))


def load_plan(path: Path) -> dict[str, Any]:
    text = path.read_text()
    return json.loads(text) if path.suffix.lower() == ".json" else plan_from_yaml(text)
