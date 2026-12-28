import itertools
import math

Step = dict[str, object]


def rebuild(steps: list[Step], changed: set[str]) -> list[str]:
    """The names of the steps that run again: the first one that copies a changed file,
    and all after it."""
    for i, step in enumerate(steps):
        if changed.intersection(step["files"]):
            return [later["name"] for later in steps[i:]]
    return []


def best_order(steps: list[Step], chance: dict[str, float]) -> list[Step]:
    """The steps in the order with the lowest expected time of a build,
    each one after all that it needs."""
    allowed = (order for order in itertools.permutations(steps) if _fits(order))
    return list(min(allowed, key=lambda order: _seconds(order, chance)))


def _fits(order: tuple[Step, ...]) -> bool:
    before: set[str] = set()
    for step in order:
        if not before.issuperset(step["needs"]):
            return False
        before.add(step["name"])
    return True


def _seconds(order: tuple[Step, ...], chance: dict[str, float]) -> float:
    files: set[str] = set()
    total = 0.0
    for step in order:
        files.update(step["files"])
        total += step["seconds"] * (1 - math.prod(1 - chance[f] for f in files))
    return total
