import numpy as np


def standard_scale_no_leakage(
    X_train: np.ndarray, X_test: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Both tables minus the means of the training rows,
    divided by their standard deviations. (N, D) and (M, D)."""
    ...
