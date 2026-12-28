from collections.abc import Callable

import numpy as np

Gradient = Callable[[np.ndarray], np.ndarray]


def hessian_times(
    grad: Gradient, x: np.ndarray, v: np.ndarray, eps: float = 1e-5
) -> np.ndarray:
    """The Hessian at x times v, from two gradients.

    grad: (N,) -> (N,); x, v: (N,). Returns (N,).
    """
    ...


def hessian(grad: Gradient, x: np.ndarray, eps: float = 1e-5) -> np.ndarray:
    """All second derivatives at x, (N, N), exactly symmetric."""
    ...
