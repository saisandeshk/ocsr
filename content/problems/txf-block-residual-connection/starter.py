import numpy as np


def residual_connection(x: np.ndarray, sublayer_output: np.ndarray) -> np.ndarray:
    """The input of a layer plus what the layer makes of it. All: (..., d)."""
    ...


def residual_connection_backward(
    grad_output: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """The gradients for x and for the output of the layer. All: (..., d)."""
    ...


def gradient_at_input(
    grad_output: np.ndarray, weights: list[np.ndarray], residual: bool = True
) -> np.ndarray:
    """From the gradient after the last layer to that before the first.

    grad_output, result: (..., d). weights: (d, d) each.
    """
    ...
