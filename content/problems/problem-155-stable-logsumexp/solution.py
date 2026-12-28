import numpy as np


def log_sum(logs: np.ndarray) -> float:
    """The logarithm of the sum of the numbers with these logarithms, (N,)."""
    largest = float(logs.max())
    if largest == -np.inf:
        return largest
    return largest + float(np.log(np.exp(logs - largest).sum()))


def authors(log_words: np.ndarray) -> np.ndarray:
    """The probability that each author wrote the page, (A,).

    log_words: (A, W), log probability of each word.
    """
    pages = log_words.sum(axis=1)
    return np.exp(pages - log_sum(pages))
