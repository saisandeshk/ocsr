import numpy as np


def softsign(x: np.ndarray) -> np.ndarray:
    """x / (1 + |x|), element by element. The result has the shape of x."""
    return x / (1 + np.abs(x))


def softsign_backward(grad_output: np.ndarray, output: np.ndarray) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the output itself.

    All have the same shape.
    """
    return grad_output * (1 - np.abs(output)) ** 2  # 1 - |y| is 1 / (1 + |x|)
