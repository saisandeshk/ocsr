from collections.abc import Callable
from typing import Literal

import numpy as np


def message_passing(
    x: np.ndarray,
    edges: np.ndarray,
    message: Callable[[np.ndarray, np.ndarray], np.ndarray],
    gather: Literal["sum", "mean", "max"] = "sum",
) -> np.ndarray:
    """What each node gathers, (N, M).

    x is (N, D), edges (E, 2) with rows (sender, receiver).
    """
    ...
