from collections.abc import Callable

Pair = tuple[int, int]
Same = Callable[[Pair, Pair], bool]


def same_difference(p: Pair, q: Pair) -> bool:
    """Whether a - b and c - d are the same number, for p = (a, b) and q = (c, d)."""
    ...


def same_ratio(p: Pair, q: Pair) -> bool:
    """Whether a / b and c / d are the same number, for p = (a, b) and q = (c, d)."""
    ...


def classes(pairs: list[Pair], same: Same) -> list[list[Pair]]:
    """The pairs in groups that stand for the same number."""
    ...


def two_answers(
    operation: Callable[[Pair, Pair], Pair], same: Same, pairs: list[Pair]
) -> tuple[Pair, Pair, Pair, Pair] | None:
    """Pairs p, q, r, s, where p is the same as r and q the same as s, for which the
    operation gives different numbers. None if there are none in the list."""
    ...
