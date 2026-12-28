import numpy as np


def hard_vote(P: np.ndarray) -> np.ndarray:
    """The class that most models like best, (N,).

    P: (M, N, K), models, rows and classes.
    """
    ...


def soft_vote(P: np.ndarray) -> np.ndarray:
    """The class with the largest mean probability, (N,). P: (M, N, K)."""
    ...


def product_vote(P: np.ndarray) -> np.ndarray:
    """The class with the largest product of probabilities, (N,). P: (M, N, K)."""
    ...
