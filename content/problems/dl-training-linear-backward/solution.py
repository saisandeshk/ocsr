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
    out_features, in_features = weight.shape
    grad_items = grad_output.reshape(-1, out_features)  # every item on a row of its own
    grad_x = grad_output @ weight
    grad_weight = grad_items.T @ x.reshape(-1, in_features)
    grad_bias = grad_items.sum(axis=0)
    return grad_x, grad_weight, grad_bias
