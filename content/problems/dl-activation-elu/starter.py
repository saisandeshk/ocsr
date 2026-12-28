import numpy as np


def elu(x: np.ndarray, alpha: float = 1.0) -> np.ndarray:
    """x where it is positive, and alpha * (exp(x) - 1) elsewhere.

    The result has the shape of x.
    """
    ...


def elu_backward(
    grad_output: np.ndarray, x: np.ndarray, alpha: float = 1.0
) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the x of the forward
    pass. All have the same shape."""
    ...
