from collections.abc import Callable

import numpy as np


def run(x: np.ndarray, blocks: list[Callable[[np.ndarray], np.ndarray]]) -> np.ndarray:
    """What comes out if each block adds its result to its input."""
    for block in blocks:
        x = x + block(x)
    return x


def by_length(x: np.ndarray, matrices: list[np.ndarray]) -> np.ndarray:
    """What arrives through all paths with exactly k blocks, for k = 0, ..., L.

    x: (D,), returns (L + 1, D).
    """
    paths = np.zeros((len(matrices) + 1, len(x)))
    paths[0] = x
    for A in matrices:
        paths[1:] += paths[:-1] @ A.T
    return paths
