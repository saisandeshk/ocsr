import numpy as np


def signs_and_logs(
    logits: np.ndarray, labels: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """1 or -1 for each label, and the logarithms of p,
    the probability of the right answer, and of 1 - p."""
    sign = np.where(labels == 1, 1.0, -1.0)
    return sign, -np.logaddexp(0, -sign * logits), -np.logaddexp(0, sign * logits)


def focal_loss(logits: np.ndarray, labels: np.ndarray, gamma: float = 2.0) -> float:
    """The mean of -(1 - p)^gamma ln p, with p the probability of the right answer.

    Both arrays have the same shape.
    """
    _, log_p, log_rest = signs_and_logs(logits, labels)
    return float(np.mean(-np.exp(gamma * log_rest) * log_p))


def focal_gradient(
    logits: np.ndarray, labels: np.ndarray, gamma: float = 2.0
) -> np.ndarray:
    """The gradient of the focal loss with respect to every score,
    in the shape of `logits`."""
    sign, log_p, log_rest = signs_and_logs(logits, labels)
    slope = np.exp(log_rest) - gamma * np.exp(log_p) * log_p
    return -sign * np.exp(gamma * log_rest) * slope / logits.size
