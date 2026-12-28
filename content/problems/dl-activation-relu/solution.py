import numpy as np


def relu_forward(x: np.ndarray) -> np.ndarray:
    """max(0, x), element by element. The result has the shape of x."""
    return np.maximum(0, x)


def relu_backward(grad_output: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the x of the forward
    pass. All have the same shape."""
    return grad_output * (x > 0)
