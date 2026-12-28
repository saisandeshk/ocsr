import itertools
import math

Step = dict[str, object]


def rebuild(steps: list[Step], changed: set[str]) -> list[str]:
    """The names of the steps that run again: the first one that copies a changed file,
    and all after it."""
    ...


def best_order(steps: list[Step], chance: dict[str, float]) -> list[Step]:
    """The steps in the order with the lowest expected time of a build,
    each one after all that it needs."""
    ...
