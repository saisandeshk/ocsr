from collections.abc import Callable

import numpy as np


def run_fused(
    steps: list[Callable[[np.ndarray], np.ndarray]], x: np.ndarray, block: int = 65536
) -> np.ndarray:
    """All steps applied to each number of x, (N,), in blocks of at most block numbers.

    A new array.
    """
    out = np.empty(len(x))
    for i in range(0, len(x), block):
        part = x[i : i + block].copy()
        for step in steps:
            part = step(part)
        out[i : i + block] = part
    return out


def bytes_moved(n: int, steps: int, fused: bool, size: int = 8) -> int:
    """The bytes between memory and processor for so many steps on n numbers,
    each step apart or all in one pass."""
    return 2 * n * size * (1 if fused else max(steps, 1))
