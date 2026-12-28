import numpy as np


def hard_vote(P: np.ndarray) -> np.ndarray:
    """The class that most models like best, (N,).

    P: (M, N, K), models, rows and classes.
    """
    votes = np.eye(P.shape[2], dtype=int)[P.argmax(axis=2)]
    return votes.sum(axis=0).argmax(axis=1)


def soft_vote(P: np.ndarray) -> np.ndarray:
    """The class with the largest mean probability, (N,). P: (M, N, K)."""
    return P.mean(axis=0).argmax(axis=1)


def product_vote(P: np.ndarray) -> np.ndarray:
    """The class with the largest product of probabilities, (N,). P: (M, N, K)."""
    return np.log(np.maximum(P, 1e-12)).sum(axis=0).argmax(axis=1)
