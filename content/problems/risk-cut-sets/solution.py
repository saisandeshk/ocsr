from math import prod
from typing import NamedTuple, Union


def cut_sets(tree: "Tree") -> set[frozenset[str]]:
    """All smallest sets of parts whose failure brings everything down."""
    if isinstance(tree, str):
        return {frozenset([tree])}
    below = [cut_sets(branch) for branch in tree.branches]
    if isinstance(tree, AnyOf):
        return _smallest(set().union(*below))
    result = {frozenset()}
    for sets in below:
        result = _smallest({a | b for a in result for b in sets})
    return result


def chance(sets: set[frozenset[str]], p: dict[str, float]) -> float:
    """The sum of the probabilities of the cut sets."""
    return sum(prod(p[part] for part in each) for each in sets)


def share(sets: set[frozenset[str]], p: dict[str, float]) -> dict[str, float]:
    """Which share of the failures would vanish if a part never broke."""
    total = chance(sets, p)
    parts = frozenset().union(*sets)
    return {part: chance({s for s in sets if part in s}, p) / total for part in parts}


def _smallest(sets):
    """Without those that contain another one."""
    kept = []
    for each in sorted(sets, key=len):
        if not any(small <= each for small in kept):
            kept.append(each)
    return set(kept)


# Ready to use:


class AnyOf(NamedTuple):
    """Fails if at least one of the branches fails."""

    branches: list["Tree"]


class AllOf(NamedTuple):
    """Fails only if all branches fail."""

    branches: list["Tree"]


Tree = Union[str, AnyOf, AllOf]
