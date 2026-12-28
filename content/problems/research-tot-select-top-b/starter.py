from collections.abc import Callable
from fractions import Fraction
from itertools import combinations, combinations_with_replacement
from math import prod

State = tuple[tuple[Fraction, str], ...]


def next_states(state: State) -> list[State]:
    """All states after two of the numbers were joined by an operation.

    An entry of a state: (value, text).
    """
    ...


def tree_search(
    numbers: tuple[int, ...], judge: Callable[[tuple], float], width: int
) -> str | None:
    """A way to make 24 of all numbers, or None.

    On each level, the `width` most promising states are kept.
    """
    ...
