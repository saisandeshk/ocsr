import numpy as np


def leaky_relu_forward(x: np.ndarray, negative_slope: float = 0.01) -> np.ndarray:
    """x where it is positive, and negative_slope times x elsewhere.

    The result has the shape of x.
    """
    return np.where(x > 0, x, negative_slope * x)


def leaky_relu_backward(
    grad_output: np.ndarray, x: np.ndarray, negative_slope: float = 0.01
) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the x of the forward
    pass. All have the same shape."""
    return np.where(x > 0, grad_output, negative_slope * grad_output)
