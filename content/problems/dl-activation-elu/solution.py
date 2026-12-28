import numpy as np


def elu(x: np.ndarray, alpha: float = 1.0) -> np.ndarray:
    """x where it is positive, and alpha * (exp(x) - 1) elsewhere.

    The result has the shape of x.
    """
    left = np.minimum(
        x, 0
    )  # np.where computes both sides for all, and exp must not see a large number
    return np.where(x > 0, x, alpha * np.expm1(left))


def elu_backward(
    grad_output: np.ndarray, x: np.ndarray, alpha: float = 1.0
) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the x of the forward
    pass. All have the same shape."""
    left = np.minimum(x, 0)
    return np.where(x > 0, grad_output, grad_output * alpha * np.exp(left))
