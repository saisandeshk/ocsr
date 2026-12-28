from collections.abc import Callable

import numpy as np


def numerical_gradient(f: Callable, x: np.ndarray, eps: float = 1e-5) -> np.ndarray:
    """The slope of f at x for every element of x, measured with a step to both sides.

    In the shape of x.
    """
    x = np.array(x, dtype=float)  # a copy, and one that can hold a small step
    grad = np.empty(x.shape)
    for i in np.ndindex(x.shape):
        middle = x[i]
        x[i] = middle + eps
        up = f(x)
        x[i] = middle - eps
        down = f(x)
        x[i] = middle
        grad[i] = (up - down) / (2 * eps)
    return grad


def relative_error(analytical: np.ndarray, numerical: np.ndarray) -> float:
    """How far apart two gradients are, compared with the larger of their sizes."""
    size = lambda a: float(np.sqrt(np.sum(np.square(a))))
    return size(np.subtract(analytical, numerical)) / max(
        size(analytical), size(numerical), 1e-12
    )


def gradient_check(
    f: Callable,
    x: np.ndarray,
    analytical_grad: np.ndarray,
    eps: float = 1e-5,
    tolerance: float = 1e-5,
) -> bool:
    """Whether analytical_grad is the slope of f at x."""
    return relative_error(analytical_grad, numerical_gradient(f, x, eps)) < tolerance
