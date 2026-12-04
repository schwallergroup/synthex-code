"""search_tree.json: the whole search state, rewritten after every node.

Written to a temp file and renamed, so a killed run leaves the last complete
state. Holds the graph and the chain: per node its frontier, and the plan the
planner replied with. Stock flags and blacklists are not stored; loading
recomputes them against the current stock.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from google.protobuf.json_format import MessageToDict, ParseDict
from synthex_schema.planner_pb2 import PlanNextStepResponse

from synthex.graph import Graph
from synthex.graph.store import graph_from_dict, graph_to_dict
from synthex.search.orchestrator import Search
from synthex.search.state import InStock, SearchState

FORMAT = 1


def save(file: Path, graph: Graph, search: Search) -> None:
    data = {
        "format": FORMAT,
        "graph": graph_to_dict(graph),
        "frontiers": [list(state.frontier) for state in search.states],
        "instances": search.instances,
        "plans": [None if plan is None else MessageToDict(plan) for plan in search.plans],
    }
    tmp = file.with_suffix(file.suffix + ".tmp")
    tmp.write_text(json.dumps(data))
    os.replace(tmp, file)


def load(file: Path, in_stock: InStock) -> tuple[Graph, Search]:
    """The graph and the chain, ready to continue: the leaf's plan is dropped, so it is expanded again."""
    data: dict[str, Any] = json.loads(file.read_text())
    if data["format"] != FORMAT:
        raise ValueError(f"{file}: search tree format {data['format']}, expected {FORMAT}")
    graph = graph_from_dict(data["graph"])
    states = [SearchState.root(graph, in_stock)]
    for frontier, instance in zip(data["frontiers"][1:], data["instances"]):
        product = graph.instances[instance].product
        states.append(states[-1].child(graph, product, graph.precursors(instance), in_stock))
        if list(states[-1].frontier) != frontier:
            raise ValueError(f"{file}: stored frontier does not rebuild")
    plans = [None if p is None else ParseDict(p, PlanNextStepResponse()) for p in data["plans"]]
    return graph, Search(states, list(data["instances"]), plans[: len(data["instances"])])
