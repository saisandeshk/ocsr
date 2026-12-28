import numpy as np


def sigmoid_forward(x: np.ndarray) -> np.ndarray:
    """1 / (1 + exp(-x)), element by element and without overflow.

    The result has the shape of x.
    """
    e = np.exp(-np.abs(x))  # never above 1
    return np.where(x < 0, e, 1) / (
        1 + e
    )  # for x < 0 the fraction is multiplied by exp(x) above and below


def sigmoid_backward(grad_output: np.ndarray, output: np.ndarray) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the output itself.

    All have the same shape.
    """
    return grad_output * output * (1 - output)
