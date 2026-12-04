"""The critic's atom and stereo accounting block.

Ports _atom_stereo_accounting (llm_expansion_strategies.py:250). The text goes
to the gateway unchanged; reporting, not ruling: the verdict stays with the critic.
"""
from __future__ import annotations

from rdkit import Chem


def accounting(product_smiles: str, reactants_smiles: str) -> str:
    product = Chem.MolFromSmiles(product_smiles)
    if product is None:
        return "Accounting unavailable: product SMILES could not be parsed."
    fragments = []
    for part in (reactants_smiles or "").split("."):
        mol = Chem.MolFromSmiles(part)
        if mol is None:
            return "Accounting unavailable: a reactant SMILES could not be parsed."
        fragments.append(mol)
    if not fragments:
        return "Accounting unavailable: no reactants supplied."

    p_counts = _heavy_atoms(product)
    r_counts: dict[str, int] = {}
    for mol in fragments:
        for symbol, n in _heavy_atoms(mol).items():
            r_counts[symbol] = r_counts.get(symbol, 0) + n

    rows, missing, surplus = [], [], []
    for symbol in sorted(set(p_counts) | set(r_counts)):
        p, r = p_counts.get(symbol, 0), r_counts.get(symbol, 0)
        d = r - p
        rows.append(f"  {symbol:<3s} product={p:<4d} precursors={r:<4d} delta={d:+d}")
        if d < 0:
            missing.append(f"{-d}x {symbol}")
        elif d > 0:
            surplus.append(f"{d}x {symbol}")

    p_a, p_u, p_b = _stereo(product)
    r_a = r_u = r_b = 0
    for mol in fragments:
        a, u, b = _stereo(mol)
        r_a, r_u, r_b = r_a + a, r_u + u, r_b + b

    return "\n".join([
        f"Product heavy atoms:    {sum(p_counts.values())}",
        f"Precursor heavy atoms:  {sum(r_counts.values())}  (across {len(fragments)} fragment(s))",
        "Per-element:",
        *rows,
        "",
        f"MISSING from precursors (present in product): {', '.join(missing) if missing else 'none'}",
        f"SURPLUS in precursors (lost in the forward step): {', '.join(surplus) if surplus else 'none'}",
        "",
        f"Stereocentres  product: {p_a} assigned / {p_u} unassigned   "
        f"precursors: {r_a} assigned / {r_u} unassigned   delta assigned={r_a - p_a:+d}",
        f"Stereo double bonds  product: {p_b}   precursors: {r_b}   delta={r_b - p_b:+d}",
    ])


def _heavy_atoms(mol: Chem.Mol) -> dict[str, int]:
    counts: dict[str, int] = {}
    for atom in mol.GetAtoms():
        symbol = atom.GetSymbol()
        if symbol != "H":
            counts[symbol] = counts.get(symbol, 0) + 1
    return counts


def _stereo(mol: Chem.Mol) -> tuple[int, int, int]:
    """(assigned centres, unassigned centres, stereo double bonds)."""
    try:
        centres = Chem.FindMolChiralCenters(mol, includeUnassigned=True, useLegacyImplementation=False)
    except Exception:
        centres = []
    assigned = sum(1 for _, tag in centres if tag != "?")
    unassigned = sum(1 for _, tag in centres if tag == "?")
    bonds = sum(1 for b in mol.GetBonds() if b.GetStereo() != Chem.BondStereo.STEREONONE)
    return assigned, unassigned, bonds
