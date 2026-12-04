"""The targets: a CSV of idx, smiles, steer_query[, strategy][, prompts], or one SMILES.

The header is optional, as today: read with one first, and without one
(columns in that order) when idx / smiles / steer_query are not all there.
An empty steer query means the default one. A single target (run.target) is
idx "0", so its files sit in runs/0/ like any other target's. Targets that
carry atom maps are refused (the root numbering).
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

DEFAULT_STEER_QUERY = (
    "Highly feasible synthesis with high overall yields, consider potential side reactions and byproducts. "
    "Also ensure no unnecesary reactions are performed."
)
COLUMNS = ("idx", "smiles", "steer_query", "strategy", "prompts")


@dataclass(frozen=True)
class Target:
    idx: str
    smiles: str
    steer_query: Optional[str] = None  # None: the default query
    strategy: Optional[Path] = None    # a route to import instead of searching
    prompts: Optional[str] = None      # prompt set for this target; None: the run's

    @property
    def effective_steer_query(self) -> str:
        return self.steer_query if self.steer_query is not None else DEFAULT_STEER_QUERY


def read_targets(path: Path) -> list[Target]:
    with path.open(newline="") as fh:
        rows = [row for row in csv.reader(fh) if row]
    if not rows:
        return []
    header = rows[0]
    if {"idx", "smiles", "steer_query"} <= set(header):
        records = [dict(zip(header, row)) for row in rows[1:]]
    else:
        records = [dict(zip(COLUMNS, row)) for row in rows]
    return [_target(record, path.parent) for record in records]


def single(smiles: str) -> Target:
    return _checked(Target(idx="0", smiles=smiles.strip()))


def find(targets: list[Target], idx: str) -> Target:
    matches = [t for t in targets if t.idx == idx]
    if len(matches) != 1:
        raise KeyError(f"target {idx!r}: {len(matches)} rows")
    return matches[0]


def _target(record: dict[str, str], base: Path) -> Target:
    strategy = (record.get("strategy") or "").strip()
    return _checked(Target(
        idx=record["idx"].strip(),
        smiles=record["smiles"].strip(),
        steer_query=record.get("steer_query") or None,
        strategy=(base / strategy) if strategy else None,
        prompts=(record.get("prompts") or "").strip() or None,
    ))


def _checked(target: Target) -> Target:
    if re.search(r":\d+\]", target.smiles):
        raise ValueError(f"target {target.idx!r} carries atom maps: {target.smiles}")
    return target
