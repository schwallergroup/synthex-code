"""Stock lookup: binary search over a memory-mapped, sorted array of 64-bit key hashes.

Two processes mapping the same file share one copy in the page cache. A key not
in stock passes only if its hash collides with one of ~23 M: about 1 in 8e11
per check. Keys must come from the one key procedure, as the file's did.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Callable, Iterable, Optional

import numpy as np

from synthex.graph import Molecule
from synthex.graph.molecule import MoleculeError, make_molecule


def key_hash(inchi_key: str) -> int:
    return int.from_bytes(hashlib.blake2b(inchi_key.encode(), digest_size=8).digest(), "big")


class Stock:
    def __init__(self, tables: list[np.ndarray], exclude: Iterable[str] = ()) -> None:
        self.tables = tables
        self.exclude = set(exclude)

    @classmethod
    def open(cls, files: Iterable[Path]) -> Stock:
        return cls([np.memmap(f, dtype=">u8", mode="r") for f in files])

    def __contains__(self, inchi_key: str) -> bool:
        if inchi_key in self.exclude:
            return False
        h = np.uint64(key_hash(inchi_key))
        for table in self.tables:
            i = int(np.searchsorted(table, h))
            if i < len(table) and table[i] == h:
                return True
        return False

    def excluding_target(self, target_smiles: str) -> Stock:
        """exclude_target_from_stock: the target is never in stock (only matters if it is)."""
        key = make_molecule(target_smiles).inchi_key
        return Stock(self.tables, self.exclude | ({key} if key in self else set()))

    def molecule_check(self) -> Callable[[Molecule], bool]:
        return lambda molecule: molecule.inchi_key in self

    def smiles_check(self) -> Callable[[str], bool]:
        """finder._stock_check: a SMILES string; one that does not parse is not in stock."""
        def check(smiles: str) -> bool:
            try:
                return make_molecule(smiles).inchi_key in self
            except MoleculeError:
                return False
        return check


def load(files: Iterable[Path], target_smiles: Optional[str] = None, exclude_target: bool = True) -> Stock:
    stock = Stock.open(files)
    return stock.excluding_target(target_smiles) if target_smiles and exclude_target else stock
