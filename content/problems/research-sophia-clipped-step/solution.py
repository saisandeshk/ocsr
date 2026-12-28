from collections.abc import Callable

import numpy as np


def curvatures(
    times: Callable[[np.ndarray], np.ndarray],
    n: int,
    rng: np.random.Generator,
    draws: int,
) -> np.ndarray:
    """An estimate of the diagonal of a matrix H, (n,), from products alone.

    times: u (n,) -> H u (n,).
    """
    total = np.zeros(n)
    for _ in range(draws):
        u = rng.choice([-1.0, 1.0], size=n)
        total += u * times(u)
    return total / draws


def sophia_step(
    w: np.ndarray,
    m: np.ndarray,
    h: np.ndarray,
    lr: float,
    gamma: float,
    eps: float = 1e-12,
) -> np.ndarray:
    """The weights after one clipped step.

    w, the mean gradient m and the curvature h: (n,). Returns (n,).
    """
    return w - lr * np.clip(m / np.maximum(gamma * h, eps), -1, 1)
