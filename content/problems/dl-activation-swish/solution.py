import numpy as np

from _load import load_solution

_sigmoid = load_solution("dl-activation-sigmoid")
sigmoid_forward, sigmoid_backward = _sigmoid.sigmoid_forward, _sigmoid.sigmoid_backward


def swish_forward(x: np.ndarray) -> np.ndarray:
    """x times the sigmoid of x, element by element. The result has the shape of x."""
    return x * sigmoid_forward(x)


def swish_backward(grad_output: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The gradient for x, from the gradient for the output and the x of the forward
    pass. All have the same shape."""
    gate = sigmoid_forward(x)
    direct = grad_output * gate
    through_gate = sigmoid_backward(grad_output * x, gate)
    return direct + through_gate
