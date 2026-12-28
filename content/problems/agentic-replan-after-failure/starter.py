import heapq
import itertools
from collections.abc import Callable

Action = tuple[str, set[str], set[str], set[str], float]


def plan(facts: set[str], goal: set[str], actions: list[Action]) -> list[str] | None:
    """The names of the actions that reach the goal at the least cost, or None."""
    ...


def reach(
    facts: set[str],
    goal: set[str],
    actions: list[Action],
    attempt: Callable[[str], bool],
) -> tuple[bool, list[str]]:
    """Whether the goal was reached in the real world,
    and everything that was attempted."""
    ...
