import numpy as np


def linear_shares(w: np.ndarray, X: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The share of each feature in the prediction of a linear model for x, (n,).

    w: (n,). X: (B, n), background.
    """
    ...


def by_group(shares: np.ndarray, groups: list[str]) -> dict[str, float]:
    """The sum of the shares of each group, the largest absolute value first.

    groups: the group of each feature.
    """
    ...
