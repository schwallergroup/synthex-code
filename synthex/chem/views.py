"""ProductViews: what codegen and the critic are shown of a product.

Ports _product_representations_from_mapped(mapped, kekulize=True)
(llm_expansion_strategies.py:414). The gateway turns the fields into text.
"""
from __future__ import annotations

from rdkit import Chem
from synthex_schema.reaction_pb2 import ProductViews


def product_views(mapped_smiles: str) -> ProductViews:
    mol = _kekulized(Chem.MolFromSmiles(mapped_smiles))
    mapped = Chem.MolToSmiles(mol, kekuleSmiles=True)

    plain = _kekulized(Chem.MolFromSmiles(mapped_smiles))
    for atom in plain.GetAtoms():
        atom.SetAtomMapNum(0)
    canonical = Chem.MolToSmiles(plain, kekuleSmiles=True)

    randoms: set[str] = set()
    for _ in range(100):  # symmetric molecules may not yield 5 distinct
        randoms.add(Chem.MolToSmiles(mol, doRandom=True, kekuleSmiles=True))
        if len(randoms) >= 5:
            break
    return ProductViews(canonical=canonical, mapped=mapped, random=sorted(randoms))


def _kekulized(mol: Chem.Mol) -> Chem.Mol:
    rw = Chem.RWMol(mol)
    Chem.Kekulize(rw, clearAromaticFlags=True)
    return rw.GetMol()
