import numpy as np


def linear_shares(w: np.ndarray, X: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The share of each feature in the prediction of a linear model for x, (n,).

    w: (n,). X: (B, n), background.
    """
    return w * (x - X.mean(axis=0))


def by_group(shares: np.ndarray, groups: list[str]) -> dict[str, float]:
    """The sum of the shares of each group, the largest absolute value first.

    groups: the group of each feature.
    """
    total: dict[str, float] = {}
    for share, group in zip(shares, groups):
        total[group] = total.get(group, 0.0) + float(share)
    return dict(sorted(total.items(), key=lambda item: abs(item[1]), reverse=True))
