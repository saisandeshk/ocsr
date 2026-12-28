from collections.abc import Callable

import numpy as np


def through_the_draw(
    df: Callable[[np.ndarray], np.ndarray], mu: float, logvar: float, eps: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Estimates of the slope of E[f(z)] in mu and in logvar,
    from f' at z = mu + sigma * eps. eps: (..., S)."""
    sigma = np.exp(0.5 * logvar)
    slope = df(mu + sigma * eps)
    return slope.mean(axis=-1), (slope * eps * sigma / 2).mean(axis=-1)


def by_score(
    f: Callable[[np.ndarray], np.ndarray], mu: float, logvar: float, eps: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The same two estimates from f itself, times the slope of the logarithm
    of the density. eps: (..., S)."""
    sigma = np.exp(0.5 * logvar)
    value = f(mu + sigma * eps)
    return (value * eps / sigma).mean(axis=-1), (value * (eps**2 - 1) / 2).mean(axis=-1)
