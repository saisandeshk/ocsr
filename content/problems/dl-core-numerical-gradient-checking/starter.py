from collections.abc import Callable

import numpy as np


def numerical_gradient(f: Callable, x: np.ndarray, eps: float = 1e-5) -> np.ndarray:
    """The slope of f at x for every element of x, measured with a step to both sides.

    In the shape of x.
    """
    ...


def relative_error(analytical: np.ndarray, numerical: np.ndarray) -> float:
    """How far apart two gradients are, compared with the larger of their sizes."""
    ...


def gradient_check(
    f: Callable,
    x: np.ndarray,
    analytical_grad: np.ndarray,
    eps: float = 1e-5,
    tolerance: float = 1e-5,
) -> bool:
    """Whether analytical_grad is the slope of f at x."""
    ...
