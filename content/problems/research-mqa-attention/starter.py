import numpy as np


def new_cache(B: int, longest: int, d: int) -> dict:
    """An empty cache: "keys" and "values", zeros of the shape (B, longest, d),
    and "length", 0."""
    ...


def step(
    x: np.ndarray,
    cache: dict,
    W_Q: np.ndarray,
    W_K: np.ndarray,
    W_V: np.ndarray,
    W_O: np.ndarray,
) -> np.ndarray:
    """What the new word (B, D) of each conversation gets from all words so far, (B, D).

    The cache grows by one.
    """
    ...
