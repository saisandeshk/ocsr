import numpy as np


def combine_embeddings(
    token_embeddings: np.ndarray, positional_embeddings: np.ndarray
) -> np.ndarray:
    """The vector of each word plus that of its place.

    Words: (B, T, d) or (T, d). Places: (T, d).
    """
    ...


def summary(x: np.ndarray) -> np.ndarray:
    """The mean of all words (T, d) after each of them has looked
    at all others, (d,)."""
    ...
