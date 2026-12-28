import numpy as np


def prelu(x: np.ndarray, alpha: float | np.ndarray) -> np.ndarray:
    """x (..., channels) where it is positive, and alpha times x elsewhere.

    alpha is a number or has shape (channels,).
    """
    ...


def prelu_backward(
    grad_output: np.ndarray, x: np.ndarray, alpha: float | np.ndarray
) -> tuple[np.ndarray, float | np.ndarray]:
    """The gradients (grad_x, grad_alpha), the first in the shape of x and the second
    in the shape of alpha."""
    ...
