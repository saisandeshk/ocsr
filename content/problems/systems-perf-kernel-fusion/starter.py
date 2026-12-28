from collections.abc import Callable

import numpy as np


def run_fused(
    steps: list[Callable[[np.ndarray], np.ndarray]], x: np.ndarray, block: int = 65536
) -> np.ndarray:
    """All steps applied to each number of x, (N,), in blocks of at most block numbers.

    A new array.
    """
    ...


def bytes_moved(n: int, steps: int, fused: bool, size: int = 8) -> int:
    """The bytes between memory and processor for so many steps on n numbers,
    each step apart or all in one pass."""
    ...
