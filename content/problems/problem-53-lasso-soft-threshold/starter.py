import numpy as np


def soft_threshold(z: np.ndarray | float, t: float) -> np.ndarray | float:
    """z moved toward 0 by t, and 0 where it is closer than that. Any shape."""
    ...


def lasso(X: np.ndarray, y: np.ndarray, reg: float, sweeps: int) -> np.ndarray:
    """Weights (d,) after so many rounds in which each weight is set to its best value.

    X: (N, d). y: (N,).
    """
    ...
