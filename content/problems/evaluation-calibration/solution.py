import numpy as np


def reliability_diagram(
    labels: np.ndarray, probabilities: np.ndarray, n_bins: int = 10
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For each bin: the mean predicted probability, the share of ones,
    and the number of cases. Each (n_bins,).

    labels: (N,), 0 or 1. probabilities: (N,), between 0 and 1.
    """
    bins = np.minimum(
        (probabilities * n_bins).astype(int), n_bins - 1
    )  # the 1 belongs to the last bin
    counts = np.bincount(bins, minlength=n_bins)
    members = np.maximum(counts, 1)
    said = np.bincount(bins, weights=probabilities, minlength=n_bins) / members
    came_true = np.bincount(bins, weights=labels, minlength=n_bins) / members
    return said, came_true, counts


def expected_calibration_error(
    labels: np.ndarray, probabilities: np.ndarray, n_bins: int = 10
) -> float:
    """The mean distance between what was said and what came true,
    each bin weighted by its cases."""
    said, came_true, counts = reliability_diagram(labels, probabilities, n_bins)
    return float(np.sum(counts * np.abs(said - came_true)) / counts.sum())
