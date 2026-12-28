import numpy as np


def on_circle(t: np.ndarray, period: float) -> np.ndarray:
    """The values t, (N,), as points on a circle that is gone round once
    in a period: (N, 2)."""
    angle = 2 * np.pi * t / period
    return np.column_stack([np.cos(angle), np.sin(angle)])


def explained(X: np.ndarray, y: np.ndarray) -> float:
    """The share of the variance of y, (N,), that a linear model explains
    with X, (N, D)."""
    A = np.column_stack([X, np.ones(len(X))])
    rest = y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
    return float(1 - rest @ rest / np.sum((y - y.mean()) ** 2))
