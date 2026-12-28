import numpy as np


def mse_gradient(
    input: np.ndarray, weight: np.ndarray, bias: np.ndarray | None, target: np.ndarray
) -> tuple[np.ndarray, np.ndarray | None]:
    """The derivatives of the mean squared error by the weights and by the biases,
    as (K, D) and (K,).

    input: (N, D). weight: (K, D). bias: (K,) or None. target: (N, K).
    """
    prediction = input @ weight.T + (0 if bias is None else bias)
    error = 2 / target.size * (prediction - target)
    return error.T @ input, None if bias is None else error.sum(axis=0)
