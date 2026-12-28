import numpy as np

from _load import load_solution

unbroadcast = load_solution("dl-core-backward-addition").unbroadcast


def mul_backward(
    grad_output: np.ndarray, a: np.ndarray, b: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients (grad_a, grad_b) of z = a * b, in the shapes of a and b.

    grad_output has the shape of z.
    """
    grad_a = unbroadcast(grad_output * b, np.shape(a))
    grad_b = unbroadcast(grad_output * a, np.shape(b))
    return grad_a, grad_b
