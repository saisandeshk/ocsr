import numpy as np


def hardtanh(x: np.ndarray, min_val: float = -1.0, max_val: float = 1.0) -> np.ndarray:
    """x, kept between the two limits. The result has the shape of x."""
    return np.clip(x, min_val, max_val)


def hardtanh_backward(
    grad_output: np.ndarray, x: np.ndarray, min_val: float = -1.0, max_val: float = 1.0
) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the x of the forward
    pass. All have the same shape."""
    return grad_output * ((x > min_val) & (x < max_val))
