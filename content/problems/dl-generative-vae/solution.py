from collections.abc import Callable

import numpy as np


def kl_to_normal(mu: np.ndarray, logvar: np.ndarray) -> np.ndarray:
    """KL divergence from N(mu, e^logvar) to N(0, 1),
    summed over the L numbers of each example. (N, L) to (N,)."""
    return 0.5 * (mu**2 + np.exp(logvar) - 1 - logvar).sum(axis=-1)


def log_likelihood(x: np.ndarray, x_hat: np.ndarray, sigma: float) -> np.ndarray:
    """ln p(x) for pixels that are spread around x_hat with the deviation sigma.

    (..., D) to (...).
    """
    return -(
        (x - x_hat) ** 2 / (2 * sigma**2) + np.log(sigma) + 0.5 * np.log(2 * np.pi)
    ).sum(axis=-1)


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
    z = mu + np.exp(0.5 * logvar) * eps
    return log_likelihood(x, decode(z), sigma).mean(axis=0) - kl_to_normal(mu, logvar)
