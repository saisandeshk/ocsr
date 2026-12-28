import numpy as np


def learn_scale(X: np.ndarray, how: str = "standard") -> tuple[np.ndarray, np.ndarray]:
    """What to subtract from each column and what to divide it by.
    how: "standard", "minmax" or "robust".

    X: (N, D). Both results (D,).
    """
    low, high = X.min(axis=0), X.max(axis=0)
    if how == "standard":
        shift, width = X.mean(axis=0), X.std(axis=0)
    elif how == "minmax":
        shift, width = low, high - low
    elif how == "robust":
        first, third = np.percentile(X, [25, 75], axis=0)
        shift, width = np.median(X, axis=0), third - first
    else:
        raise ValueError(f'how is {how!r}, and can be "standard", "minmax" or "robust"')
    # Equal values can have a standard deviation of 1e-17. Comparing the ends is exact.
    return shift, np.where((width > 0) & (high > low), width, 1.0)


def apply_scale(X: np.ndarray, shift: np.ndarray, width: np.ndarray) -> np.ndarray:
    """The table with each column shifted and divided."""
    return (X - shift) / width
