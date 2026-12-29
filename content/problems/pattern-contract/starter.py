from collections.abc import Callable
from itertools import product


def first_difference(
    make: Callable[[], object],
    reference: Callable[[], object],
    calls: list[tuple],
    longest: int,
) -> list[tuple] | None:
    """The shortest sequence of calls with which the two objects behave differently."""
    ...
