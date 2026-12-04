"""generate_strategies: a molecules CSV in, the run's targets CSV out.

Ports the original's generate-strategies CLI: one gateway call per molecule asking
for N one-sentence strategies, then one target row per strategy, `<slug>_s<k>`,
carrying the strategy as its steer query. With a stock summary the steer query
also carries the hard starting-material constraint, as today.

This is the one stage that makes targets rather than working on one, so the
Snakefile runs it as a checkpoint and reads the targets back afterwards.
"""
from __future__ import annotations

import csv
import re
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from rdkit import Chem
from synthex_schema.gateway_pb2 import TaskRequest
from synthex_schema.strategies_pb2 import GenerateStrategiesRequest

from synthex.services.gateway import Gateway

ID_COLUMNS = ("npaid", "idx")
CONSTRAINT = (
    "HARD CONSTRAINT — STARTING MATERIALS: The synthesis may ONLY use starting materials from the stock set "
    "below, and every route MUST terminate exclusively on building blocks belonging to one of these classes. "
    "Do NOT introduce any precursor, reagent, or building block that falls outside this set; if a disconnection "
    "would require one, pick a different disconnection. The available stock set is:"
)


class MoleculesError(ValueError):
    pass


@dataclass(frozen=True)
class Input:
    name: str
    smiles: str
    starting_material: Optional[str] = None
    human_guidance: Optional[str] = None


def slug(name: str) -> str:
    """Lowercase, every run of other characters an underscore (the original's _slug)."""
    return re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_").lower() or "mol"


def canonical(smiles: str) -> str:
    mol = Chem.MolFromSmiles(smiles.strip())
    if mol is None:
        raise MoleculesError(f"Invalid SMILES: {smiles.strip()!r}")
    return Chem.MolToSmiles(mol)


def read_molecules(path: Path) -> list[Input]:
    """idx (or npaid) and smiles, with optional starting_material and human_guidance / guidance."""
    with path.open(newline="") as fh:
        rows = list(csv.DictReader(fh))
        header = rows[0].keys() if rows else []
    if "smiles" not in header:
        raise MoleculesError(f"{path}: no 'smiles' column (header: {list(header)})")
    id_column = next((c for c in ID_COLUMNS if c in header), None)
    if id_column is None:
        raise MoleculesError(f"{path}: no 'npaid' or 'idx' column (header: {list(header)})")
    guidance = "human_guidance" if "human_guidance" in header else "guidance"
    return [
        Input(row[id_column], row["smiles"].strip(),
              (row.get("starting_material") or "").strip() or None,
              (row.get(guidance) or "").strip() or None)
        for row in rows if (row.get("smiles") or "").strip()
    ]


def steer_query(strategy: str, stock_summary: Optional[str]) -> str:
    if not stock_summary:
        return strategy
    return f"Use the following strategy to synthesise this molecule: {strategy}\n\n{CONSTRAINT}\n{stock_summary}"


def generate(gateway: Gateway, molecule: Input, count: int, stock_summary: Optional[str]) -> list[str]:
    request = GenerateStrategiesRequest(smiles=canonical(molecule.smiles), n_strategies=count)
    for field, value in (("stock_summary", stock_summary), ("starting_material", molecule.starting_material),
                         ("human_guidance", molecule.human_guidance)):
        if value:
            setattr(request, field, value)
    reply = gateway.run(TaskRequest(id=uuid.uuid4().hex, generate_strategies=request)).generate_strategies
    return list(reply.strategies)


def rows_for(molecule: Input, strategies: list[str], stock_summary: Optional[str]) -> list[dict[str, str]]:
    name = slug(molecule.name)
    return [{"idx": f"{name}_s{k}", "smiles": canonical(molecule.smiles), "steer_query": steer_query(s, stock_summary)}
            for k, s in enumerate(strategies, start=1)]


def write_targets(rows: list[dict[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["idx", "smiles", "steer_query"])
        writer.writeheader()
        writer.writerows(rows)


def run(gateway: Gateway, molecules: list[Input], out: Path, count: int = 5,
        stock_summary: Optional[str] = None, workers: int = 8,
        on_error: Any = None) -> list[dict[str, str]]:
    """Every molecule's strategies as target rows, in the molecules' order.

    A molecule whose strategies cannot be generated is left out, as today: its
    rows would be a target the pipeline then searches on a missing strategy."""
    def one(molecule: Input) -> list[dict[str, str]]:
        try:
            return rows_for(molecule, generate(gateway, molecule, count, stock_summary), stock_summary)
        except Exception as error:
            if on_error is not None:
                on_error(molecule, error)
            return []

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        rows = [row for rows in pool.map(one, molecules) for row in rows]
    write_targets(rows, out)
    return rows
