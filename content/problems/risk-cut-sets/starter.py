from math import prod
from typing import NamedTuple, Union


def cut_sets(tree: "Tree") -> set[frozenset[str]]:
    """All smallest sets of parts whose failure brings everything down."""
    ...


def chance(sets: set[frozenset[str]], p: dict[str, float]) -> float:
    """The sum of the probabilities of the cut sets."""
    ...


def share(sets: set[frozenset[str]], p: dict[str, float]) -> dict[str, float]:
    """Which share of the failures would vanish if a part never broke."""
    ...


# Ready to use:


class AnyOf(NamedTuple):
    """Fails if at least one of the branches fails."""

    branches: list["Tree"]


class AllOf(NamedTuple):
    """Fails only if all branches fail."""

    branches: list["Tree"]


Tree = Union[str, AnyOf, AllOf]
