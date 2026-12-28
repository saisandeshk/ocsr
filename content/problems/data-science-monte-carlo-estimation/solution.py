from collections.abc import Callable

import numpy as np


def estimate(
    draw: Callable[[np.random.Generator, int], np.ndarray],
    error: float,
    rng: np.random.Generator,
    block: int = 10_000,
) -> tuple[float, float, int]:
    """The mean of random results, its standard error and their number,
    with as many blocks as it takes."""
    n, total, squares = 0, 0.0, 0.0
    while True:
        z = draw(rng, block)
        n, total, squares = n + block, total + z.sum(), squares + (z**2).sum()
        mean = total / n
        off = np.sqrt(max(0.0, squares - n * mean**2) / (n - 1) / n)
        if off <= error:
            return float(mean), float(off), n
