import numpy as np


def ridge_regression_closed_form(
    input: np.ndarray, target: np.ndarray, alpha: float = 1.0
) -> tuple[np.ndarray, np.ndarray]:
    """The weights (1, D) and the bias (1,) with the smallest squared error plus alpha
    times the squared weights.

    input: (N, D). target: (N,).
    """
    X = np.column_stack([input, np.ones(len(input))])
    price = np.full(X.shape[1], float(alpha))
    price[-1] = 0  # the bias is free
    theta = np.linalg.solve(X.T @ X + np.diag(price), X.T @ target)
    return theta[None, :-1], theta[-1:]
