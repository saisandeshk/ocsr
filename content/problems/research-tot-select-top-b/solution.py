from collections.abc import Callable
from fractions import Fraction
from itertools import combinations, combinations_with_replacement
from math import prod

State = tuple[tuple[Fraction, str], ...]


def next_states(state: State) -> list[State]:
    """All states after two of the numbers were joined by an operation.

    An entry of a state: (value, text).
    """
    states = []
    for i, j in combinations(range(len(state)), 2):
        (a, x), (b, y) = state[i], state[j]
        results = [
            (a + b, f"({x} + {y})"),
            (a - b, f"({x} - {y})"),
            (b - a, f"({y} - {x})"),
            (a * b, f"({x} * {y})"),
        ]
        if b != 0:
            results.append((a / b, f"({x} / {y})"))
        if a != 0:
            results.append((b / a, f"({y} / {x})"))
        rest = state[:i] + state[i + 1 : j] + state[j + 1 :]
        states += [(*rest, result) for result in results]
    return states


def tree_search(
    numbers: tuple[int, ...], judge: Callable[[tuple], float], width: int
) -> str | None:
    """A way to make 24 of all numbers, or None.

    On each level, the `width` most promising states are kept.
    """
    kept = [tuple((Fraction(n), str(n)) for n in numbers)]
    while len(kept[0]) > 2:
        states = [new for state in kept for new in next_states(state)]
        states.sort(
            key=lambda state: judge(tuple(value for value, _ in state)), reverse=True
        )
        kept = states[:width]
    for state in kept:
        for ((value, text),) in next_states(state):
            if value == 24:
                return text
    return None
