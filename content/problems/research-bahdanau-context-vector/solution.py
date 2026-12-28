import numpy as np


def context_vector(weights: np.ndarray, H: np.ndarray) -> np.ndarray:
    """The weighted sum of the source vectors.

    weights: (J,) or (B, J). H: (J, d) or (B, J, d). Result: (d,) or (B, d).
    """
    return np.einsum("...j,...jk->...k", weights, H)


def context_backward(
    grad_c: np.ndarray, weights: np.ndarray, H: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """From the gradient of the context, (d,) or (B, d), to those of weights and H,
    in their shapes."""
    grad_weights = np.einsum("...k,...jk->...j", grad_c, H)
    grad_H = np.einsum("...k,...j->...jk", grad_c, weights)
    return grad_weights, grad_H
