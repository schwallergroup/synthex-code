"""routes.llm_guided.json: one route per search leaf.

Ports the original's route gathering and its ReactionTree.to_dict / hash_key,
so the file matches the original's byte for byte.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable, Optional

from rdkit import Chem
from rdkit.Chem import Descriptors

from synthex.graph import Graph, Instance, Molecule
from synthex.graph.reaction import action_metadata

InStock = Callable[[Molecule], bool]
LeafPath = list[str]  # instance ids, root to leaf


def gather_routes(
    graph: Graph,
    leaf_paths: list[LeafPath],
    in_stock: InStock,
    max_routes: int,
    tree_path: str,
    strategy_overview: Optional[str] = None,
) -> list[dict[str, Any]]:
    """Every leaf's route: deduplicated, longest first, at most ``max_routes``."""
    paths = _dedup(graph, leaf_paths)
    paths = sorted(paths, key=len, reverse=True)[:max_routes]
    paths = _dedup(graph, paths)
    metadata: dict[str, Any] = {"tree_path": tree_path}
    if strategy_overview:
        metadata["strategy_overview"] = strategy_overview
    return [route_dict(graph, path, in_stock, metadata) for path in paths]


def write_routes(routes: list[dict[str, Any]], file: Path) -> None:
    file.write_text(json.dumps(routes, indent=2))


def route_dict(graph: Graph, path: LeafPath, in_stock: InStock, metadata: dict[str, Any]) -> dict[str, Any]:
    """One route as ReactionTree.to_dict(include_metadata=True)."""
    made = _made(graph, path)
    root = {"route_metadata": dict(metadata)}
    root.update(_mol_node(graph, graph.root_molecule, made, in_stock))
    root["lmdata"] = {}
    return root


def route_hash(graph: Graph, path: LeafPath) -> str:
    """ReactionTree.hash_key: sha224 over the route, by InChI keys only."""
    made = _made(graph, path)

    def mol_hash(molecule: Molecule) -> str:
        instance = made.get(molecule.id)
        return _digest(molecule.inchi_key, [reaction_hash(instance)] if instance else [])

    def reaction_hash(instance: Instance) -> str:
        precursors = graph.precursors(instance.id)
        key = hashlib.sha224()
        for item in [graph.product(instance.id).inchi_key, ">>", *sorted(m.inchi_key for m in precursors)]:
            key.update(item.encode())
        return _digest(key.hexdigest(), [mol_hash(m) for m in precursors])

    return mol_hash(graph.root_molecule)


def _mol_node(graph: Graph, molecule: Molecule, made: dict[str, Instance], in_stock: InStock) -> dict[str, Any]:
    node: dict[str, Any] = {
        "type": "mol",
        "hide": False,
        "smiles": molecule.smiles,
        "is_chemical": True,
        "in_stock": in_stock(molecule),
    }
    instance = made.get(molecule.id)
    if instance:
        node["children"] = [_reaction_node(graph, instance, made, in_stock)]
    return node


def _reaction_node(graph: Graph, instance: Instance, made: dict[str, Instance], in_stock: InStock) -> dict[str, Any]:
    product, precursors = graph.product(instance.id), graph.precursors(instance.id)
    metadata = action_metadata(graph.reactions[instance.reaction], product)
    mapped = f"{product.mapped_smiles}>>{'.'.join(m.mapped_smiles for m in precursors)}"
    if ":" in mapped:
        metadata["mapped_reaction_smiles"] = mapped
    return {
        "type": "reaction",
        "hide": False,
        "smiles": f"{product.smiles}>>{'.'.join(m.smiles for m in precursors)}",
        "is_reaction": True,
        "metadata": metadata,
        "children": [_mol_node(graph, m, made, in_stock) for m in sorted(precursors, key=_weight)],
    }


def _made(graph: Graph, path: LeafPath) -> dict[str, Instance]:
    """Product molecule id -> the instance that expands it on this route."""
    return {graph.instances[i].product: graph.instances[i] for i in path}


def _dedup(graph: Graph, paths: list[LeafPath]) -> list[LeafPath]:
    seen, unique = set(), []
    for path in paths:
        key = route_hash(graph, path)
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def _digest(head: str, children: list[str]) -> str:
    hash_ = hashlib.sha224(head.encode())
    for child in sorted(children):
        hash_.update(child.encode())
    return hash_.hexdigest()


def _weight(molecule: Molecule) -> float:
    return Descriptors.ExactMolWt(Chem.MolFromSmiles(molecule.smiles))
