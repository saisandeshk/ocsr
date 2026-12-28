import numpy as np


def context_vector(weights: np.ndarray, H: np.ndarray) -> np.ndarray:
    """The weighted sum of the source vectors.

    weights: (J,) or (B, J). H: (J, d) or (B, J, d). Result: (d,) or (B, d).
    """
    ...


def context_backward(
    grad_c: np.ndarray, weights: np.ndarray, H: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """From the gradient of the context, (d,) or (B, d), to those of weights and H,
    in their shapes."""
    ...
