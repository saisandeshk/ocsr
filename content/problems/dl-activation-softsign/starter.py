import numpy as np


def softsign(x: np.ndarray) -> np.ndarray:
    """x / (1 + |x|), element by element. The result has the shape of x."""
    ...


def softsign_backward(grad_output: np.ndarray, output: np.ndarray) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the output itself.

    All have the same shape.
    """
    ...
