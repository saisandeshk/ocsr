import numpy as np


def dropout_mask(
    rng: np.random.Generator, shape: int | tuple[int, ...], p: float
) -> np.ndarray:
    """A boolean array of this shape, each element False with probability p."""
    return rng.random(shape) >= p


def dropout_forward(x: np.ndarray, mask: np.ndarray, p: float) -> np.ndarray:
    """x / (1 - p) where the mask is true, and 0 elsewhere.

    The result has the shape of x.
    """
    return x * mask / (1 - p)


def dropout_backward(grad_output: np.ndarray, mask: np.ndarray, p: float) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the mask of the forward
    pass. All have the same shape."""
    return grad_output * mask / (1 - p)
