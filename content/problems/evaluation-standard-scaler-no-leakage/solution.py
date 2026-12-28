import numpy as np


def standard_scale_no_leakage(
    X_train: np.ndarray, X_test: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Both tables minus the means of the training rows,
    divided by their standard deviations. (N, D) and (M, D)."""
    mean = X_train.mean(axis=0)
    varies = X_train.max(axis=0) > X_train.min(axis=0)
    width = np.where(varies, X_train.std(axis=0), 1.0)
    return (X_train - mean) / width, (X_test - mean) / width
