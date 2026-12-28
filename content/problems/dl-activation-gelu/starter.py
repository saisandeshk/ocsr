import math

import numpy as np


def gelu_forward(x: np.ndarray) -> np.ndarray:
    """x times the probability that a normal number is smaller than x.

    The result has the shape of x.
    """
    ...


def gelu_backward(grad_output: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the x of the forward
    pass. All have the same shape."""
    ...
