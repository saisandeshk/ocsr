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
    ...
