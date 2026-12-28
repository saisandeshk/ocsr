from typing import Literal

import numpy as np


def gather(
    X: np.ndarray, A: np.ndarray, how: Literal["sum", "mean", "max"]
) -> np.ndarray:
    """What each node gets from its neighbors, (N, D). X is (N, D), A (N, N)."""
    ...


def gin_layer(
    X: np.ndarray, A: np.ndarray, W1: np.ndarray, W2: np.ndarray, eps: float = 0.0
) -> np.ndarray:
    """New features, (N, D_out), from X, (N, D), with the weights W1, (D, H),
    and W2, (H, D_out)."""
    ...
