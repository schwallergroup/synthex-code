"""ProductViews as text: the product block codegen and the critic are shown."""
from __future__ import annotations

from synthex_schema.reaction_pb2 import ProductViews

KEKULE_NOTE = (
    "(Structures are shown in Kekule form: every bond order is explicit, aromatic rings are "
    "written as alternating single and double bonds.)"
)


def product_block(views: ProductViews) -> str:
    """_product_representations_from_mapped(kekulize=True): the note, then the views."""
    lines = [KEKULE_NOTE, f"Canonical:   {views.canonical}", f"Atom-mapped: {views.mapped}"]
    lines += [f"Random #{i}:   {r}" for i, r in enumerate(views.random, 1)]
    return "\n".join(lines)
