import numpy as np

from _load import load_solution

sigmoid_forward = load_solution("dl-activation-sigmoid").sigmoid_forward
softplus = load_solution("dl-activation-softplus").softplus


def mish_forward(x: np.ndarray) -> np.ndarray:
    """x times the tanh of softplus(x), element by element.

    The result has the shape of x.
    """
    return x * np.tanh(softplus(x))


def mish_backward(grad_output: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the x of the forward
    pass. All have the same shape."""
    t = np.tanh(softplus(x))
    grad_t = grad_output * x
    grad_a = grad_t * (1 - t**2)
    return (
        grad_a * sigmoid_forward(x) + grad_output * t
    )  # x is used by the first step and by the last
