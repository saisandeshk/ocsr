import numpy as np


def residual_connection(x: np.ndarray, sublayer_output: np.ndarray) -> np.ndarray:
    """The input of a layer plus what the layer makes of it. All: (..., d)."""
    return x + sublayer_output


def residual_connection_backward(
    grad_output: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients for x and for the output of the layer. All: (..., d)."""
    return grad_output, grad_output


def gradient_at_input(
    grad_output: np.ndarray, weights: list[np.ndarray], residual: bool = True
) -> np.ndarray:
    """From the gradient after the last layer to that before the first.

    grad_output, result: (..., d). weights: (d, d) each.
    """
    grad = grad_output
    for W in reversed(weights):
        through = grad @ W
        grad = grad + through if residual else through
    return grad
