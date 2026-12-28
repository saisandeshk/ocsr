import numpy as np


def combine_embeddings(
    token_embeddings: np.ndarray, positional_embeddings: np.ndarray
) -> np.ndarray:
    """The vector of each word plus that of its place.

    Words: (B, T, d) or (T, d). Places: (T, d).
    """
    words, places = token_embeddings.shape[-2], len(positional_embeddings)
    if words != places:
        raise ValueError(f"{words} words and {places} places")
    return token_embeddings + positional_embeddings


def summary(x: np.ndarray) -> np.ndarray:
    """The mean of all words (T, d) after each of them has looked
    at all others, (d,)."""
    scores = x @ x.T / np.sqrt(x.shape[1])
    weights = np.exp(scores - scores.max(axis=1, keepdims=True))
    weights /= weights.sum(axis=1, keepdims=True)
    return (weights @ x).mean(axis=0)
