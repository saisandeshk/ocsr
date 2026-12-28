import numpy as np


def mdn_loss(raw: np.ndarray, y: np.ndarray) -> float:
    """The mean of -ln p(y).

    raw: (N, 3K), for each example K scores, K centers and K log-widths. y: (N,).
    """
    ...


def mixture_mean(raw: np.ndarray) -> np.ndarray:
    """The mean of each mixture, (N,). raw: (N, 3K)."""
    ...
