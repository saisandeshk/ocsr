import numpy as np


def contrastive_loss(
    Z: np.ndarray, pairs: np.ndarray, same: np.ndarray, margin: float = 1.0
) -> float:
    """The mean loss of the pairs.

    Z: (N, K), places. pairs: (P, 2), row numbers. same: (P,) of bool.
    """
    ...


def contrastive_gradient(
    Z: np.ndarray, pairs: np.ndarray, same: np.ndarray, margin: float = 1.0
) -> np.ndarray:
    """The slope of the mean loss for each place, (N, K)."""
    ...
