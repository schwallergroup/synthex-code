"""synthex's stock for AiZynthFinder: `stock: {emolecule: {type: leaf_solver.stock.HashStock, path: ...}}`.

The table is the one synthex builds (synthex/stock/build.py): sorted big-endian
uint64 hashes of InChI keys, memory-mapped, so tree_builder and leaf_solver share
one copy in the page cache. Keys are made as synthex makes them:
parse unsanitised, sanitise, maps off, MolToInchiKey; key_hash is synthex's.
"""
from __future__ import annotations

import hashlib

import numpy as np
from aizynthfinder.context.stock.queries import StockQueryMixin
from rdkit import Chem
from rdkit.Chem import AllChem


def key_hash(inchi_key: str) -> int:
    return int.from_bytes(hashlib.blake2b(inchi_key.encode(), digest_size=8).digest(), "big")


def inchi_key(smiles: str) -> str:
    mol = Chem.MolFromSmiles(smiles, sanitize=False)
    AllChem.SanitizeMol(mol)
    for atom in mol.GetAtoms():
        atom.SetAtomMapNum(0)
    return Chem.MolToInchiKey(mol)


class HashStock(StockQueryMixin):
    def __init__(self, path: str) -> None:
        self.table = np.memmap(path, dtype=">u8", mode="r")

    def __contains__(self, mol) -> bool:
        try:
            h = np.uint64(key_hash(inchi_key(mol.smiles)))
        except Exception:  # a molecule that does not sanitise is not in stock
            return False
        i = int(np.searchsorted(self.table, h))
        return i < len(self.table) and self.table[i] == h

    def __len__(self) -> int:
        return len(self.table)
