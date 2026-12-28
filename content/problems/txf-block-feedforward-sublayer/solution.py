import numpy as np

from _load import load_solution

linear_forward = load_solution("dl-training-linear-forward").linear_forward
linear_backward = load_solution("dl-training-linear-backward").linear_backward
_gelu = load_solution("dl-activation-gelu")
gelu_forward, gelu_backward = _gelu.gelu_forward, _gelu.gelu_backward


def feedforward_sublayer(
    x: np.ndarray,
    weight1: np.ndarray,
    bias1: np.ndarray,
    weight2: np.ndarray,
    bias2: np.ndarray,
) -> np.ndarray:
    """Two linear layers with a GELU between them.

    x, result: (..., d). weight1: (h, d). weight2: (d, h).
    """
    hidden = gelu_forward(linear_forward(x, weight1, bias1))
    return linear_forward(hidden, weight2, bias2)


def feedforward_backward(
    grad_output: np.ndarray,
    x: np.ndarray,
    weight1: np.ndarray,
    bias1: np.ndarray,
    weight2: np.ndarray,
    bias2: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """The gradients (grad_x, grad_weight1, grad_bias1, grad_weight2, grad_bias2).

    grad_output: (..., d).
    """
    before = linear_forward(x, weight1, bias1)
    hidden = gelu_forward(before)

    grad_hidden, grad_weight2, grad_bias2 = linear_backward(
        grad_output, hidden, weight2
    )
    grad_before = gelu_backward(grad_hidden, before)
    grad_x, grad_weight1, grad_bias1 = linear_backward(grad_before, x, weight1)
    return grad_x, grad_weight1, grad_bias1, grad_weight2, grad_bias2
