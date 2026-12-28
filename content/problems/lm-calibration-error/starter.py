import numpy as np

from _load import load_solution

expected_calibration_error = load_solution(
    "evaluation-calibration"
).expected_calibration_error


def nll(scores: np.ndarray, labels: np.ndarray, T: float) -> float:
    """The mean negative log-probability of the correct classes at this temperature.

    scores: (N, C). labels: the correct classes, (N,).
    """
    ...


def best_temperature(scores: np.ndarray, labels: np.ndarray) -> float:
    """The temperature from 0.05 to 20 with the lowest nll."""
    ...


def certainty(scores: np.ndarray, T: float) -> np.ndarray:
    """The largest probability of each row at this temperature, (N,)."""
    ...
