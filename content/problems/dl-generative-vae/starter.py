from collections.abc import Callable

import numpy as np


def kl_to_normal(mu: np.ndarray, logvar: np.ndarray) -> np.ndarray:
    """KL divergence from N(mu, e^logvar) to N(0, 1),
    summed over the L numbers of each example. (N, L) to (N,)."""
    ...


def log_likelihood(x: np.ndarray, x_hat: np.ndarray, sigma: float) -> np.ndarray:
    """ln p(x) for pixels that are spread around x_hat with the deviation sigma.

    (..., D) to (...).
    """
    ...


def elbo(
    x: np.ndarray,
    mu: np.ndarray,
    logvar: np.ndarray,
    decode: Callable[[np.ndarray], np.ndarray],
    sigma: float,
    eps: np.ndarray,
) -> np.ndarray:
    """The bound below ln p(x) for each x of (N, D), with mu and logvar, (N, L),
    and the noise of S draws, (S, N, L). Returns (N,)."""
    ...
