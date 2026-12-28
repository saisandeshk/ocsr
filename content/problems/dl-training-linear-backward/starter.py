import numpy as np


def linear_backward(
    grad_output: np.ndarray, x: np.ndarray, weight: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The gradients (grad_x, grad_weight, grad_bias) of a linear layer
    y = x @ weight.T + bias.

    grad_output: (..., out_features). x: (..., in_features).
    weight: (out_features, in_features).
    The results have the shapes of x, of weight, and (out_features,).
    """
    ...
