import numpy as np


def reliability_diagram(
    labels: np.ndarray, probabilities: np.ndarray, n_bins: int = 10
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For each bin: the mean predicted probability, the share of ones,
    and the number of cases. Each (n_bins,).

    labels: (N,), 0 or 1. probabilities: (N,), between 0 and 1.
    """
    ...


def expected_calibration_error(
    labels: np.ndarray, probabilities: np.ndarray, n_bins: int = 10
) -> float:
    """The mean distance between what was said and what came true,
    each bin weighted by its cases."""
    ...
