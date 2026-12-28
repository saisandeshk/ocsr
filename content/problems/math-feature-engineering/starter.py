import numpy as np


def on_circle(t: np.ndarray, period: float) -> np.ndarray:
    """The values t, (N,), as points on a circle that is gone round once
    in a period: (N, 2)."""
    ...


def explained(X: np.ndarray, y: np.ndarray) -> float:
    """The share of the variance of y, (N,), that a linear model explains
    with X, (N, D)."""
    ...
