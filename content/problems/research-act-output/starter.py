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
    ...
