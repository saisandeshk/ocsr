import numpy as np


def rmsnorm_forward(x: np.ndarray, gamma: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """Every vector divided by the root of its mean square, times gamma.

    x: (..., d) in float16, float32 or float64. gamma: (d,).
    The result has the shape and the type of x.
    """
    wide = x.astype(
        np.promote_types(x.dtype, np.float32)
    )  # a square in float16 overflows from 256 on
    rms = np.sqrt(np.mean(wide**2, axis=-1, keepdims=True) + eps)
    return (gamma * (wide / rms)).astype(x.dtype)
