import numpy as np


def layer_norm_forward(
    x: np.ndarray, gamma: np.ndarray, beta: np.ndarray, eps: float = 1e-5
) -> np.ndarray:
    """Every vector along the last axis with mean 0 and variance 1,
    then scaled and shifted.

    x, result: (..., d). gamma, beta: (d,).
    """
    ...
