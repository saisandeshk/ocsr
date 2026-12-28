import numpy as np


def logistic_grad_hess(y: np.ndarray, raw: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The first and second derivative of the logistic loss by the score, for each row.

    y: (N,), each 0 or 1. raw: (N,), the scores.
    """
    ...


def leaf_weight(G: float, H: float, lam: float) -> float:
    """The best value for a leaf whose rows have the sums G and H."""
    ...


def split_gain(
    G_L: float, H_L: float, G_R: float, H_R: float, lam: float, gamma: float
) -> float:
    """By how much the loss falls when a leaf is divided into these two sides,
    minus the price gamma."""
    ...
