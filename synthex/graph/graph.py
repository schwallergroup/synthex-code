"""The graph: Molecule -> Reaction -> Molecule, rooted at the target.

The only owner of chemistry state. Append-only: nodes go in and are never
changed or removed. A reaction is joined to molecules through its instances. The graph keeps every reaction the search makes, also those whose child
the search rejects or leaves unused; which ones are in use is search state.

Map numbering: under v2 every map is handed out once in the whole graph, so a
number names one atom wherever a route goes. v1 is today's rule,
kept to replay the recorded runs, whose ops quote its numbers.
"""
from __future__ import annotations

from typing import Any, Iterable, Optional

from synthex.graph.molecule import Molecule, MoleculeError, make_molecule, map_numbers
from synthex.graph.reaction import Instance, Reaction, make_reaction
from synthex.graph.version import Versions


NUMBERINGS = ("v1", "v2")


class Graph:
    def __init__(self, root: Molecule, target_smiles: str, steer_query: str, numbering: str = "v2") -> None:
        if numbering not in NUMBERINGS:
            raise ValueError(f"unknown map numbering {numbering!r}")
        self.root = root.id
        self.numbering = numbering
        self._issued: set[int] = set()
        self.target_smiles = target_smiles  # as given in the target row; the validator and editor see this
        self.steer_query = steer_query  # the effective query, default already substituted
        self.molecules: dict[str, Molecule] = {}
        self.reactions: dict[str, Reaction] = {}
        self.instances: dict[str, Instance] = {}
        self._by_inchi_key: dict[str, list[str]] = {}
        self.versions = Versions()
        self._instances_of: dict[str, list[str]] = {}
        self._reactions_on: dict[str, list[str]] = {}
        self._insert_molecule(root)

    @classmethod
    def new(cls, target_smiles: str, steer_query: str, numbering: str = "v2") -> Graph:
        return cls(make_molecule(target_smiles), target_smiles, steer_query, numbering)

    @classmethod
    def restore(
        cls,
        root: str,
        target_smiles: str,
        steer_query: str,
        molecules: Iterable[Molecule],
        reactions: Iterable[Reaction],
        instances: Iterable[Instance],
        numbering: str,
    ) -> Graph:
        """Rebuild from stored nodes, in creation order. No RDKit."""
        molecules = list(molecules)
        graph = cls(next(m for m in molecules if m.id == root), target_smiles, steer_query, numbering)
        for molecule in molecules:
            if molecule.id != root:
                graph._insert_molecule(molecule)
        for reaction in reactions:
            graph.reactions[reaction.id] = reaction
        for instance in instances:
            graph._insert_instance(instance)
        return graph

    def add_reaction(
        self,
        product: str,
        reactants_smiles: str,
        ops: list[dict[str, Any]],
        **fields: Any,
    ) -> Optional[tuple[Reaction, Instance]]:
        """Make a reaction on ``product`` and store it with its first instance and precursors.

        ``fields`` are ``make_reaction``'s keywords. Returns None, leaving the
        graph unchanged, if a fragment fails.
        """
        issued = set(self._issued) if self.numbering == "v2" else None
        try:
            reaction, instance, precursors = make_reaction(self.molecules[product], reactants_smiles, ops, issued=issued, **fields)
        except MoleculeError:
            return None
        for molecule in precursors:
            self._insert_molecule(molecule)
        self.reactions[reaction.id] = reaction
        self._insert_instance(instance)
        return reaction, instance

    @property
    def root_molecule(self) -> Molecule:
        return self.molecules[self.root]

    def instances_of(self, reaction: str) -> list[Instance]:
        """Every ride on a reaction, in creation order."""
        return [self.instances[i] for i in self._instances_of.get(reaction, [])]

    def product(self, instance: str) -> Molecule:
        return self.molecules[self.instances[instance].product]

    def precursors(self, instance: str) -> list[Molecule]:
        """The reactants, in executor order."""
        return [self.molecules[m] for m in self.instances[instance].reactants]

    def reactions_on(self, molecule: str) -> list[Reaction]:
        """Reactions with an instance on this molecule as product, in creation order."""
        return [self.reactions[r] for r in self._reactions_on.get(molecule, [])]

    def occurrences(self, inchi_key: str) -> list[Molecule]:
        """Every copy of a molecule, in creation order."""
        return [self.molecules[m] for m in self._by_inchi_key.get(inchi_key, [])]

    def _insert_molecule(self, molecule: Molecule) -> None:
        self.molecules[molecule.id] = molecule
        self._issued |= map_numbers(molecule.mapped_smiles)
        self._by_inchi_key.setdefault(molecule.inchi_key, []).append(molecule.id)

    def _insert_instance(self, instance: Instance) -> None:
        self.instances[instance.id] = instance
        self._instances_of.setdefault(instance.reaction, []).append(instance.id)
        on_product = self._reactions_on.setdefault(instance.product, [])
        if instance.reaction not in on_product:
            on_product.append(instance.reaction)
