import numpy as np


def prelu(x: np.ndarray, alpha: float | np.ndarray) -> np.ndarray:
    """x (..., channels) where it is positive, and alpha times x elsewhere.

    alpha is a number or has shape (channels,).
    """
    return np.where(x > 0, x, alpha * x)


def prelu_backward(
    grad_output: np.ndarray, x: np.ndarray, alpha: float | np.ndarray
) -> tuple[np.ndarray, float | np.ndarray]:
    """The gradients (grad_x, grad_alpha), the first in the shape of x and the second
    in the shape of alpha."""
    grad_x = np.where(x > 0, grad_output, alpha * grad_output)
    copied = tuple(
        range(x.ndim - np.ndim(alpha))
    )  # the axes along which alpha was broadcast
    grad_alpha = np.sum(grad_output * np.minimum(x, 0), axis=copied)
    return grad_x, grad_alpha
