import numpy as np


def _log_p(d: np.ndarray, noise: float) -> np.ndarray:
    """The logarithm of the probability that the one wins who is ahead by d."""
    with np.errstate(divide="ignore"):
        return np.logaddexp(np.log1p(-noise) - np.logaddexp(0, -d), np.log(noise / 2))


def _slope(d: np.ndarray, noise: float) -> np.ndarray:
    """The derivative of _log_p with respect to d."""
    return np.exp(
        np.log1p(-noise) - np.logaddexp(0, -d) - np.logaddexp(0, d) - _log_p(d, noise)
    )


def reward_model_nll(
    y: np.ndarray, r_a: np.ndarray, r_b: np.ndarray, noise: float = 0.0
) -> np.ndarray:
    """The loss of a vote: y is 1 for a, 0 for b and 1/2 for a draw.

    noise: the share of votes that are a coin toss.
    """
    d = np.subtract(r_a, r_b)
    return -(y * _log_p(d, noise) + (1 - y) * _log_p(-d, noise))


def reward_model_nll_gradient(
    y: np.ndarray, r_a: np.ndarray, r_b: np.ndarray, noise: float = 0.0
) -> np.ndarray:
    """The derivative of the loss with respect to r_a."""
    d = np.subtract(r_a, r_b)
    return (1 - y) * _slope(-d, noise) - y * _slope(d, noise)
