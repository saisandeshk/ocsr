import numpy as np


def tanh_forward(x: np.ndarray) -> np.ndarray:
    """The hyperbolic tangent, element by element, written with exponentials.

    The result has the shape of x.
    """
    ...


def tanh_backward(grad_output: np.ndarray, output: np.ndarray) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the output itself.

    All have the same shape.
    """
    ...
