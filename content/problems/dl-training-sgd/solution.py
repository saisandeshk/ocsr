from collections.abc import Callable

import numpy as np


def sgd_step(
    params: list[np.ndarray], grads: list[np.ndarray], lr: float
) -> list[np.ndarray]:
    """One step against the gradient, for every array. Returns new arrays."""
    return [param - lr * grad for param, grad in zip(params, grads, strict=True)]


def descend(grad: Callable, start: np.ndarray, lr: float, steps: int) -> np.ndarray:
    """The way of gradient descent: the start and the point after each step.

    (steps + 1, *start.shape).
    """
    path = [start]
    for _ in range(steps):
        path += sgd_step([path[-1]], [grad(path[-1])], lr)
    return np.array(path)
