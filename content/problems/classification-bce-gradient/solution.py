import numpy as np


def bce_gradient(
    input: np.ndarray, p: np.ndarray, target: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The derivatives of the mean cross-entropy by the weights and by the bias,
    as (1, D) and (1,).

    input: (N, D). p: (N, 1), the predicted probabilities. target: (N, 1), 0 or 1.
    """
    error = (p - target) / len(input)
    return error.T @ input, error.sum(axis=0)
