import math
from collections.abc import Callable

import numpy as np


def left_open(open_places: int, steps: int) -> list[int]:
    """How many of the open places are still open after each step:
    few are filled at first, and many at the end."""
    ...


def fill(
    predict: Callable[[np.ndarray], np.ndarray],
    tokens: np.ndarray,
    steps: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """The row tokens, (n,), with every -1 filled in.

    predict gives the probabilities, (n, V), for such a row.
    """
    ...


# Ready to use:


def knows(pictures: np.ndarray, V: int) -> Callable[[np.ndarray], np.ndarray]:
    """A network that knows these pictures, (P, n),
    and says what stands where in those that fit best so far."""

    def predict(tokens: np.ndarray) -> np.ndarray:
        fits = ((pictures == tokens) & (tokens >= 0)).sum(axis=1)
        return (pictures[fits == fits.max()][:, :, None] == np.arange(V)).mean(axis=0)

    return predict
