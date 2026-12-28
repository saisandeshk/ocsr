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
    n = len(x)
    shares, base = np.zeros(n), 0.0
    for _ in range(runs):
        row = background[rng.integers(len(background))]
        order = rng.permutation(n)
        rank = np.argsort(order)
        stages = np.where(rank < np.arange(n + 1)[:, None], x, row)
        out = f(stages)
        shares[order] += np.diff(out)
        base += float(out[0])
    return shares / runs, base / runs
