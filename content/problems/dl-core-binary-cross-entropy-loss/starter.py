import numpy as np


def bce_loss_forward(
    probs: np.ndarray, target: np.ndarray, reduction: str = "mean"
) -> float | np.ndarray:
    """-log of the probability that was given to what is true: the mean, the "sum",
    or with "none" each one."""
    ...


def bce_loss_backward(
    probs: np.ndarray,
    target: np.ndarray,
    reduction: str = "mean",
    grad_output: float | np.ndarray = 1.0,
) -> np.ndarray:
    """The gradient for probs, in their shape."""
    ...
