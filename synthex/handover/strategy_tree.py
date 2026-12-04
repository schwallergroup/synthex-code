"""strategy_tree.json: the searched route, enriched from the ops trace.

Ports build_initial_strategy_tree (strategy_tree_builder.py:278): the route as
load_route_trees_from_tree_json builds it (molecule strings re-read from their
mapped SMILES, children in executor order), the representative route (first
solved, else first), enrich_route_metadata from the accepted trace lines, and
route_tree_to_strategy_tree.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Optional


from synthex.chem.maps import without_maps
from synthex.graph import Graph, Molecule
from synthex.graph.reaction import action_metadata

InStock = Callable[[Molecule], bool]


def strategy_tree(graph: Graph, leaf_paths: list[list[str]], in_stock: InStock, trace: list[dict[str, Any]]) -> dict[str, Any]:
    return convert(enriched_route(graph, leaf_paths, in_stock, trace))


def enriched_route(graph: Graph, leaf_paths: list[list[str]], in_stock: InStock, trace: list[dict[str, Any]]) -> dict[str, Any]:
    """The representative route with each step's strategy resolved; version 0 is built from it."""
    route = _representative([_route(graph, path, in_stock) for path in leaf_paths])
    _enrich(route, [line for line in trace if line.get("outcome") == "accepted"])
    return route


def write(tree: dict[str, Any], file: Path) -> None:
    file.write_text(json.dumps(tree, indent=2))


def canon(smiles: Optional[str]) -> Optional[str]:
    """Canonical SMILES, maps stripped; None for an empty or unparsable one."""
    return without_maps(str(smiles).strip()) if smiles else None


def _route(graph: Graph, path: list[str], in_stock: InStock) -> dict[str, Any]:
    """load_route_trees_from_tree_json for one leaf: mol and reaction nodes as stored."""
    root = graph.root_molecule

    def mol_node(molecule: Molecule, stored: str) -> dict[str, Any]:
        plain = canon(stored) or stored
        return {"type": "mol", "smiles": plain, "is_chemical": True, "in_stock": in_stock(molecule), "children": []}

    nodes = {root.id: mol_node(root, graph.target_smiles)}
    for instance_id in path:
        instance = graph.instances[instance_id]
        product, precursors = graph.product(instance_id), graph.precursors(instance_id)
        parent = nodes[product.id]
        children = [mol_node(m, m.mapped_smiles) for m in precursors]
        metadata = action_metadata(graph.reactions[instance.reaction], product)
        metadata["mapped_reaction_smiles"] = f"{product.mapped_smiles}>>{'.'.join(m.mapped_smiles for m in precursors)}"
        parent["children"] = [{
            "type": "reaction",
            "smiles": f"{parent['smiles']}>>{'.'.join(c['smiles'] for c in children)}",
            "is_reaction": True,
            "metadata": metadata,
            "children": children,
        }]
        nodes.update({m.id: c for m, c in zip(precursors, children)})
    return nodes[root.id]


def _representative(routes: list[dict[str, Any]]) -> dict[str, Any]:
    def solved(node: dict[str, Any]) -> bool:
        children = node.get("children") or []
        if not children:
            return bool(node.get("in_stock"))
        return all(solved(m) for rxn in children for m in rxn.get("children") or [])

    return next((route for route in routes if solved(route)), routes[0])


def _ops_key(ops: Any) -> str:
    return json.dumps(ops, sort_keys=True)


def _enrich(route: dict[str, Any], accepted: list[dict[str, Any]]) -> None:
    """enrich_route_metadata: per step, the strategy and critic of its accepted trace line."""
    by_prod_ops: dict[tuple[str, str], list] = {}
    by_prod: dict[str, list] = {}
    for line in accepted:
        prod = canon(line.get("mol_smiles"))
        if prod:
            by_prod.setdefault(prod, []).append(line)
            by_prod_ops.setdefault((prod, _ops_key(line.get("ops"))), []).append(line)

    def visit(mol_node: dict[str, Any]) -> None:
        for rxn in mol_node.get("children") or []:
            meta = rxn.setdefault("metadata", {})
            prod = canon(mol_node.get("smiles"))
            line = None
            if prod:
                if meta.get("operations") is not None:
                    exact = by_prod_ops.get((prod, _ops_key(meta["operations"])))
                    if exact:
                        line = exact[-1]
                if line is None and prod in by_prod:
                    line = by_prod[prod][-1]

            if meta.get("strategy"):
                meta["strategy_source"] = "metadata"
            elif line is not None and line.get("strategy"):
                meta["strategy"] = line["strategy"]
                meta["strategy_source"] = "ops_trace"
            elif meta.get("reaction_prompt"):
                meta["strategy_source"] = "reaction_prompt"
            elif meta.get("original_strategy"):
                meta["strategy_source"] = "original_strategy"

            if line is not None:
                if line.get("ops_analysis") and not meta.get("ops_analysis"):
                    meta["ops_analysis"] = line["ops_analysis"]
                if "verdict" in line and not meta.get("critic"):
                    meta["critic"] = {"verdict": line.get("verdict"), "reason": line.get("reason") or line.get("critique")}

            for child in rxn.get("children") or []:
                visit(child)

    visit(route)


def _forward(rxn_smiles: str) -> str:
    if ">>" not in rxn_smiles:
        return rxn_smiles
    lhs, rhs = rxn_smiles.split(">>", 1)
    return f"{rhs}>>{lhs}"


def convert(mol_node: dict[str, Any]) -> dict[str, Any]:
    """route_tree_to_strategy_tree: reactions forward, the metadata a step offers."""
    out: dict[str, Any] = {"molecule": mol_node.get("smiles"), "in_stock": bool(mol_node.get("in_stock", False))}
    reactions = [c for c in mol_node.get("children") or [] if c.get("type") == "reaction"]
    if not reactions:
        return out
    rxn = reactions[0]
    meta = rxn.get("metadata") or {}
    out["reaction_smiles"] = _forward(rxn.get("smiles", ""))
    if meta.get("mapped_reaction_smiles"):
        out["mapped_reaction_smiles"] = _forward(meta["mapped_reaction_smiles"])
    strategy = meta.get("strategy") or meta.get("reaction_prompt") or meta.get("original_strategy")
    if strategy:
        out["strategy"] = strategy
    for key in ("step_id", "strategy_source", "step_rationale", "reaction_conditions", "ops_analysis", "critic"):
        if meta.get(key):
            out[key] = meta[key]
    if meta.get("operations") is not None:
        out["ops"] = meta["operations"]
    out["children"] = [convert(m) for m in rxn.get("children") or [] if m.get("type") == "mol"]
    return out
