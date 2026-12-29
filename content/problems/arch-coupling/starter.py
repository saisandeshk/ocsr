import ast
from collections import defaultdict


def uses(sources: dict[str, str]) -> dict[str, set[str]]:
    """Which of the modules each module imports."""
    ...


def measure(used: dict[str, set[str]]) -> dict[str, tuple[int, int, float]]:
    """For each part, how many use it, how many it uses, and the instability."""
    ...


def uphill(used: dict[str, set[str]]) -> list[tuple[str, str]]:
    """The pairs of parts in which the first one uses one that is less stable."""
    ...


# Ready to use:


def part_of(module: str) -> str:
    """The name of a module without its last piece."""
    return module.rpartition(".")[0]
