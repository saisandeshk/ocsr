import numpy as np


def mse_loss_forward(
    input: np.ndarray, target: np.ndarray, reduction: str = "mean"
) -> float | np.ndarray:
    """The squared error: its mean over all elements, its sum, or with "none" each one,
    in the shape of input."""
    squared = (input - target) ** 2
    return {"none": lambda: squared, "sum": squared.sum, "mean": squared.mean}[
        reduction
    ]()


def mse_loss_backward(
    input: np.ndarray,
    target: np.ndarray,
    reduction: str = "mean",
    grad_output: float | np.ndarray = 1.0,
) -> np.ndarray:
    """The gradient for input, in its shape."""
    parts = input.size if reduction == "mean" else 1
    return grad_output * 2 * (input - target) / parts
