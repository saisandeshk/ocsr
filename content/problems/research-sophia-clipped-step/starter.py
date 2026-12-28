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
    ...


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
    ...
