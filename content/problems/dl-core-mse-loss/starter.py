import numpy as np


def mse_loss_forward(
    input: np.ndarray, target: np.ndarray, reduction: str = "mean"
) -> float | np.ndarray:
    """The squared error: its mean over all elements, its sum, or with "none" each one,
    in the shape of input."""
    ...


def mse_loss_backward(
    input: np.ndarray,
    target: np.ndarray,
    reduction: str = "mean",
    grad_output: float | np.ndarray = 1.0,
) -> np.ndarray:
    """The gradient for input, in its shape."""
    ...
