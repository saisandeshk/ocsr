import numpy as np


def kl(
    mu_new: np.ndarray, sigma_new: np.ndarray, mu_old: np.ndarray, sigma_old: np.ndarray
) -> float:
    """The KL divergence of the new normal distributions from the old ones,
    added up over all joints. All: (d,)."""
    spread = (sigma_new**2 + (mu_new - mu_old) ** 2) / (2 * sigma_old**2)
    return float(np.sum(np.log(sigma_old / sigma_new) + spread - 0.5))


def trusted_step(grad: np.ndarray, sigma: np.ndarray, limit: float) -> np.ndarray:
    """The change of the means, (d,), that gains most with a divergence
    of at most `limit`."""
    return up_to(sigma**2 * grad, sigma, limit)


def plain_step(grad: np.ndarray, sigma: np.ndarray, limit: float) -> np.ndarray:
    """The change of the means, (d,), along the gradient, as far as the limit allows."""
    return up_to(grad, sigma, limit)


def up_to(direction: np.ndarray, sigma: np.ndarray, limit: float) -> np.ndarray:
    """The longest step in this direction whose divergence is at most `limit`."""
    divergence = np.sum((direction / sigma) ** 2) / 2
    return (
        direction * np.sqrt(limit / divergence)
        if divergence > 0
        else np.zeros(len(direction))
    )
