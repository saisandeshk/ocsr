import math

import numpy as np


def parts(raw: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The logarithms of the shares, the centers and the logarithms
    of the widths, (N, K) each."""
    scores, mu, log_sigma = np.split(raw, 3, axis=1)
    return scores - np.logaddexp.reduce(scores, axis=1, keepdims=True), mu, log_sigma


def mdn_loss(raw: np.ndarray, y: np.ndarray) -> float:
    """The mean of -ln p(y).

    raw: (N, 3K), for each example K scores, K centers and K log-widths. y: (N,).
    """
    log_share, mu, log_sigma = parts(raw)
    distance = (y[:, None] - mu) * np.exp(-log_sigma)
    log_bell = -0.5 * distance**2 - log_sigma - 0.5 * math.log(2 * math.pi)
    return float(-np.logaddexp.reduce(log_share + log_bell, axis=1).mean())


def mixture_mean(raw: np.ndarray) -> np.ndarray:
    """The mean of each mixture, (N,). raw: (N, 3K)."""
    log_share, mu, _ = parts(raw)
    return (np.exp(log_share) * mu).sum(axis=1)
