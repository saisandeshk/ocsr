import numpy as np


def rmsnorm_forward(x: np.ndarray, gamma: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """Every vector divided by the root of its mean square, times gamma.

    x: (..., d) in float16, float32 or float64. gamma: (d,).
    The result has the shape and the type of x.
    """
    ...
