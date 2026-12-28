from collections.abc import Callable
from typing import Any

import numpy as np


def think(
    state: Any,
    step: Callable[[Any], tuple[Any, float | np.ndarray, float]],
    limit: int = 100,
    eps: float = 0.01,
) -> tuple[float | np.ndarray, int, float]:
    """The weighted mean of the answers, the number of steps and the ponder cost.

    step: state -> (next state, answer, how sure it is that it may stop, from 0 to 1).
    """
    mean, before, n = 0.0, 0.0, 0
    while True:
        state, answer, h = step(state)
        n += 1
        if n == limit or before + h >= 1 - eps:
            rest = 1 - before
            return mean + rest * answer, n, n + rest
        mean = mean + h * answer
        before += h
