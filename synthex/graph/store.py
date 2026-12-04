"""Graph and versions to and from plain dicts.

The graph dict goes into search_tree.json, written by search/tree_file.py.
The versions dict is versions.json, written at handover and after every edit
pass. Lists keep creation order, so indexes rebuild identically.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from synthex.graph.graph import Graph
from synthex.graph.molecule import Molecule
from synthex.graph.reaction import Instance, Reaction
from synthex.graph.version import EditPass, Step, ToolCall, Verdict, Version, Versions


def graph_to_dict(graph: Graph) -> dict[str, Any]:
    return {
        "root": graph.root,
        "target_smiles": graph.target_smiles,
        "steer_query": graph.steer_query,
        "numbering": graph.numbering,
        "molecules": [asdict(m) for m in graph.molecules.values()],
        "reactions": [asdict(r) for r in graph.reactions.values()],
        "instances": [asdict(i) for i in graph.instances.values()],
    }


def graph_from_dict(data: dict[str, Any]) -> Graph:
    return Graph.restore(
        root=data["root"],
        target_smiles=data["target_smiles"],
        steer_query=data["steer_query"],
        molecules=[Molecule(**m) for m in data["molecules"]],
        reactions=[Reaction(**r) for r in data["reactions"]],
        instances=[Instance(**{**i, "reactants": tuple(i["reactants"])}) for i in data["instances"]],
        numbering=data["numbering"],
    )


def versions_to_dict(versions: Versions) -> dict[str, Any]:
    return {
        "steps": [asdict(s) for s in versions.steps.values()],
        "versions": [asdict(v) for v in versions.versions],
        "verdicts": [asdict(v) for v in versions.verdicts],
    }


def versions_from_dict(data: dict[str, Any]) -> Versions:
    versions = Versions()
    for s in data["steps"]:
        versions.steps[s["id"]] = Step(**s)
    for v in data["versions"]:
        versions.versions.append(_version(v))
    for v in data["verdicts"]:
        versions.verdicts.append(Verdict(**v))
    return versions


def _version(data: dict[str, Any]) -> Version:
    made_by = data["made_by"]
    if made_by is not None:
        calls = tuple(ToolCall(**c) for c in made_by["tool_calls"])
        made_by = EditPass(made_by["edit_log"], made_by["turns"], calls)
    return Version(data["number"], data["parent"], data["target"], tuple(data["steps"]), made_by)
