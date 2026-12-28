import numpy as np


def keep_probability(counts: np.ndarray, t: float) -> np.ndarray:
    """The probability of each word to stay in the text, (V,).

    t: the share up to which every word stays.
    """
    share = counts / counts.sum()
    return np.sqrt(t / np.maximum(share, t))


def thin_out(
    token_ids: np.ndarray, keep: np.ndarray, rng: np.random.Generator
) -> np.ndarray:
    """What is left of a text if each token stays with the probability of its word."""
    return token_ids[rng.random(len(token_ids)) < keep[token_ids]]


def share_afterwards(counts: np.ndarray, t: float) -> np.ndarray:
    """The share of each word in what is left, on average, (V,)."""
    left = counts * keep_probability(counts, t)
    return left / left.sum()
