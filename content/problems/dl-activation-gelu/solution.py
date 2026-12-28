import math

import numpy as np

_erf = np.vectorize(math.erf, otypes=[float])


def _below(x: np.ndarray) -> np.ndarray:
    """The probability that a normal number is smaller than x."""
    return 0.5 * (1 + _erf(x / math.sqrt(2)))


def gelu_forward(x: np.ndarray) -> np.ndarray:
    """x times the probability that a normal number is smaller than x.

    The result has the shape of x.
    """
    return x * _below(x)


def gelu_backward(grad_output: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the x of the forward
    pass. All have the same shape."""
    bell = np.exp(-0.5 * x**2) / math.sqrt(2 * math.pi)  # the slope of _below
    return grad_output * (_below(x) + x * bell)
