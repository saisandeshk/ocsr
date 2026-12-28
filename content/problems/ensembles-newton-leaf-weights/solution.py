import numpy as np


def logistic_grad_hess(y: np.ndarray, raw: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The first and second derivative of the logistic loss by the score, for each row.

    y: (N,), each 0 or 1. raw: (N,), the scores.
    """
    if not np.isin(y, (0, 1)).all():
        raise ValueError("The labels must be 0 or 1.")
    # Beyond 500 the probability is 0 or 1 to all digits,
    # and e^500 still fits into a float.
    p = 1 / (1 + np.exp(-np.clip(raw, -500, 500)))
    return p - y, p * (1 - p)


def leaf_weight(G: float, H: float, lam: float) -> float:
    """The best value for a leaf whose rows have the sums G and H."""
    if lam <= 0:
        raise ValueError(f"lam is {lam}, and it must be above 0.")
    return -G / (H + lam)


def split_gain(
    G_L: float, H_L: float, G_R: float, H_R: float, lam: float, gamma: float
) -> float:
    """By how much the loss falls when a leaf is divided into these two sides,
    minus the price gamma."""
    if lam <= 0:
        raise ValueError(f"lam is {lam}, and it must be above 0.")

    def saved(G, H):
        return G**2 / (H + lam)

    return (saved(G_L, H_L) + saved(G_R, H_R) - saved(G_L + G_R, H_L + H_R)) / 2 - gamma
