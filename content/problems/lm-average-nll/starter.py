import numpy as np


def average_nll(words: list[str], probs: np.ndarray, itos: list[str]) -> float:
    """The mean of -log p over all pairs of all words,
    each read with itos[0] in front and behind it."""
    ...
