from collections.abc import Callable

import numpy as np


def partial_derivative(
    f: Callable[[np.ndarray], float], x: np.ndarray, index: int, eps: float = 1e-5
) -> float:
    """The slope of f at x, (N,), when only the input at this index changes."""
    above, below = np.array(x, float), np.array(x, float)
    above[index] += eps
    below[index] -= eps
    return float((f(above) - f(below)) / (2 * eps))


def gradient(
    f: Callable[[np.ndarray], float], x: np.ndarray, eps: float = 1e-5
) -> np.ndarray:
    """The slopes of f at x, (N,), along all inputs. Returns (N,)."""
    return np.array([partial_derivative(f, x, i, eps) for i in range(len(x))])
