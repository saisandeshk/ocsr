from collections.abc import Callable
from math import factorial

import numpy as np


def shapley(
    f: Callable[[np.ndarray], float], x: np.ndarray, baseline: np.ndarray
) -> np.ndarray:
    """The share of each feature in f(x) - f(baseline), as a mean over all orders.

    x, baseline: (n,).
    """
    ...
