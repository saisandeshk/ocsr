import numpy as np

from _load import load_solution

expected_calibration_error = load_solution(
    "evaluation-calibration"
).expected_calibration_error


def nll(scores: np.ndarray, labels: np.ndarray, T: float) -> float:
    """The mean negative log-probability of the correct classes at this temperature.

    scores: (N, C). labels: the correct classes, (N,).
    """
    return float(-np.mean(log_softmax(scores / T)[np.arange(len(labels)), labels]))


def best_temperature(scores: np.ndarray, labels: np.ndarray) -> float:
    """The temperature from 0.05 to 20 with the lowest nll."""
    of_right = scores[np.arange(len(labels)), labels].mean()
    low, high = 1 / 20, 1 / 0.05
    for _ in range(50):
        beta = (low + high) / 2
        expected = np.sum(np.exp(log_softmax(scores * beta)) * scores, axis=1).mean()
        low, high = (low, beta) if expected > of_right else (beta, high)
    return 2 / (low + high)


def certainty(scores: np.ndarray, T: float) -> np.ndarray:
    """The largest probability of each row at this temperature, (N,)."""
    return np.exp(log_softmax(scores / T)).max(axis=1)


def log_softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(axis=1, keepdims=True)
    return z - np.log(np.exp(z).sum(axis=1, keepdims=True))
