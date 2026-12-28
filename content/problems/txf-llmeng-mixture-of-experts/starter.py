from collections.abc import Callable

import numpy as np


def route(x: np.ndarray, W: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """The numbers of the best k experts for each word, best first,
    and their weights, both (N, k).

    x: (N, d). W: (d, E).
    """
    ...


def mixture(
    x: np.ndarray,
    W: np.ndarray,
    experts: list[Callable[[np.ndarray], np.ndarray]],
    k: int,
) -> np.ndarray:
    """The weighted sum of what the k experts of each word say, (N, d).

    Each expert is called at most once.
    """
    ...
