import numpy as np


def cross_entropy_forward(
    logits: np.ndarray, target: np.ndarray, reduction: str = "mean"
) -> float | np.ndarray:
    """-log p of the right class: the mean over all rows, their sum,
    or with "none" each one.

    logits: (..., classes). target: (...), whole numbers.
    """
    ...


def cross_entropy_backward(
    logits: np.ndarray,
    target: np.ndarray,
    reduction: str = "mean",
    grad_output: float | np.ndarray = 1.0,
) -> np.ndarray:
    """The gradient for the logits, in their shape.

    grad_output: a number, or with "none" one for each row.
    """
    ...
