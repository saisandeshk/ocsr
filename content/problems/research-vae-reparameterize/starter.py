from collections.abc import Callable

import numpy as np


def through_the_draw(
    df: Callable[[np.ndarray], np.ndarray], mu: float, logvar: float, eps: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Estimates of the slope of E[f(z)] in mu and in logvar,
    from f' at z = mu + sigma * eps. eps: (..., S)."""
    ...


def by_score(
    f: Callable[[np.ndarray], np.ndarray], mu: float, logvar: float, eps: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The same two estimates from f itself, times the slope of the logarithm
    of the density. eps: (..., S)."""
    ...
