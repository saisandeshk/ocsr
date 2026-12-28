import heapq

import numpy as np


def assign(scores: np.ndarray, seats: int) -> np.ndarray:
    """The number of the expert for each word, or -1, (N,).
    Words that are turned down try their next choice.

    scores: (N, E), how much each word and each expert suit each other.
    """
    ...


def dropped(scores: np.ndarray, seats: int) -> float:
    """The share of words without a seat if each may only try its first choice."""
    ...
