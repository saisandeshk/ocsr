import numpy as np


def softplus(x: np.ndarray, beta: float = 1.0) -> np.ndarray:
    """log(1 + exp(beta * x)) / beta, element by element.

    The result has the shape of x.
    """
    z = beta * x
    return (
        np.maximum(z, 0) + np.log1p(np.exp(-np.abs(z)))
    ) / beta  # the exponent is never positive
