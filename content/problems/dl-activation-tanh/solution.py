import numpy as np


def tanh_forward(x: np.ndarray) -> np.ndarray:
    """The hyperbolic tangent, element by element, written with exponentials.

    The result has the shape of x.
    """
    m = np.expm1(
        -2 * np.abs(x)
    )  # exp(-2|x|) - 1, between -1 and 0, with all its digits for tiny x
    return np.copysign(m / (2 + m), x)


def tanh_backward(grad_output: np.ndarray, output: np.ndarray) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the output itself.

    All have the same shape.
    """
    return grad_output * (1 - output**2)
