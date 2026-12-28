import numpy as np


def unbroadcast(grad: np.ndarray, shape: tuple[int, ...]) -> np.ndarray:
    """The gradient for an input of this shape that was broadcast
    to the shape of grad."""
    grad = np.asarray(grad)
    new = grad.ndim - len(shape)  # the axes that broadcasting has put in front
    stretched = [new + i for i, length in enumerate(shape) if length == 1]
    return grad.sum(axis=(*range(new), *stretched), keepdims=True).reshape(shape)


def add_backward(
    grad_output: np.ndarray,
    shape_a: tuple[int, ...] = (),
    shape_b: tuple[int, ...] = (),
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients (grad_a, grad_b) of z = a + b, in the shapes of a and b.

    grad_output has the shape of z.
    """
    return unbroadcast(grad_output, shape_a), unbroadcast(grad_output, shape_b)
