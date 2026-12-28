import numpy as np


def unbroadcast(grad: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    """The gradient for an input of this shape that was broadcast
    to the shape of grad."""
    ...


def add_backward(
    grad_output: np.ndarray,
    shape_a: tuple[int, ...] = (),
    shape_b: tuple[int, ...] = (),
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients (grad_a, grad_b) of z = a + b, in the shapes of a and b.

    grad_output has the shape of z.
    """
    ...
