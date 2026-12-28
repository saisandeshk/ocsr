import numpy as np


def log(p: np.ndarray) -> np.ndarray:
    """The logarithm, but never below -100."""
    return np.log(np.maximum(p, np.exp(-100.0)))


def bce_loss_forward(
    probs: np.ndarray, target: np.ndarray, reduction: str = "mean"
) -> float | np.ndarray:
    """-log of the probability that was given to what is true: the mean, the "sum",
    or with "none" each one."""
    losses = -(target * log(probs) + (1 - target) * log(1 - probs))
    return {"none": lambda: losses, "sum": losses.sum, "mean": losses.mean}[reduction]()


def bce_loss_backward(
    probs: np.ndarray,
    target: np.ndarray,
    reduction: str = "mean",
    grad_output: float | np.ndarray = 1.0,
) -> np.ndarray:
    """The gradient for probs, in their shape."""
    parts = probs.size if reduction == "mean" else 1
    return (
        grad_output * (probs - target) / np.maximum(probs * (1 - probs), 1e-12) / parts
    )
