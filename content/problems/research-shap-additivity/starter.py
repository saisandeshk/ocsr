from collections.abc import Callable

import numpy as np


def sampled_shares(
    f: Callable[[np.ndarray], np.ndarray],
    x: np.ndarray,
    background: np.ndarray,
    runs: int,
    rng: np.random.Generator,
) -> tuple[np.ndarray, float]:
    """The mean change of f for each feature, (n,), over random orders,
    and the mean of f over the rows drawn.

    f: (K, n) to (K,). x: (n,). background: (B, n).
    """
    ...
