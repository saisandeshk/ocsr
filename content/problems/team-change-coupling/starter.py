from collections import Counter
from itertools import combinations


def crossings(commits: list[set[str]], owner: dict[str, str]) -> int:
    """How many commits touch the files of more than one team."""
    ...


def hidden_ties(
    commits: list[set[str]], owner: dict[str, str], least: int, largest: int
) -> list[tuple[str, str, float]]:
    """Pairs of files of different teams that often change together."""
    ...


def best_move(
    commits: list[set[str]], owner: dict[str, str]
) -> tuple[str, str, int] | None:
    """The change of ownership of one file that saves the most crossings."""
    ...
