import numpy as np


def closed_form_linear_regression(
    input: np.ndarray, target: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The weights (1, D) and the bias (1,) with the smallest squared error.

    input: (N, D). target: (N,).
    """
    X = np.column_stack(
        [input, np.ones(len(input))]
    )  # the bias is the weight of a feature that is always 1
    theta, *_ = np.linalg.lstsq(X, target, rcond=None)
    return theta[None, :-1], theta[-1:]
