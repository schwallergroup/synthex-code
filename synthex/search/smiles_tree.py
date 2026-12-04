"""The previous-reactions list the planner sees.

Ports LLMGuidedMctsNode.get_smiles_tree (node.py:1418) with its defaults
(mapped=False, retro=True); no caller passes either flag.
"""
from __future__ import annotations

from synthex.graph import Molecule


def smiles_tree(frontiers: list[list[Molecule]]) -> list[str]:
    """One retro reaction per edge from the root state to this one.

    ``frontiers`` holds each search state's molecules in frontier order, root
    state first. Each state is joined with ``.``; molecules found on both sides
    of an edge are dropped by string comparison, every copy, as the original does.
    """
    states = [".".join(m.smiles for m in frontier) for frontier in frontiers]
    reactions = []
    for before, after in zip(states, states[1:]):
        left, right = before.split("."), after.split(".")
        if not any(s in left for s in right):
            reactions.append(f"{before}>>{after}")
            continue
        kept_left = [s for s in left if s not in right]
        kept_right = [s for s in right if s not in left]
        reactions.append(f"{'.'.join(kept_left)}>>{'.'.join(kept_right)}")
    return reactions
