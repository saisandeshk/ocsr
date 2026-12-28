import math
from collections.abc import Callable


def ucb1(pull: Callable[[int], float], arms: int, rounds: int) -> list[int]:
    """The arms that are pulled in this many rounds: each one once,
    then always the one with the largest index.

    pull(arm) pulls an arm and returns its reward.
    """
    ...
