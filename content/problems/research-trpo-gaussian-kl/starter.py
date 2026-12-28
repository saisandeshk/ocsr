import numpy as np


def kl(
    mu_new: np.ndarray, sigma_new: np.ndarray, mu_old: np.ndarray, sigma_old: np.ndarray
) -> float:
    """The KL divergence of the new normal distributions from the old ones,
    added up over all joints. All: (d,)."""
    ...


def trusted_step(grad: np.ndarray, sigma: np.ndarray, limit: float) -> np.ndarray:
    """The change of the means, (d,), that gains most with a divergence
    of at most `limit`."""
    ...


def plain_step(grad: np.ndarray, sigma: np.ndarray, limit: float) -> np.ndarray:
    """The change of the means, (d,), along the gradient, as far as the limit allows."""
    ...
