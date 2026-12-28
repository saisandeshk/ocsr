import numpy as np


def log_softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - logits.max(
        axis=-1, keepdims=True
    )  # so that no exponent is above 0
    return shifted - np.log(np.exp(shifted).sum(axis=-1, keepdims=True))


def cross_entropy_forward(
    logits: np.ndarray, target: np.ndarray, reduction: str = "mean"
) -> float | np.ndarray:
    """-log p of the right class: the mean over all rows, their sum,
    or with "none" each one.

    logits: (..., classes). target: (...), whole numbers.
    """
    losses = -np.take_along_axis(log_softmax(logits), target[..., None], axis=-1)[
        ..., 0
    ]
    return {"none": lambda: losses, "sum": losses.sum, "mean": losses.mean}[reduction]()


def cross_entropy_backward(
    logits: np.ndarray,
    target: np.ndarray,
    reduction: str = "mean",
    grad_output: float | np.ndarray = 1.0,
) -> np.ndarray:
    """The gradient for the logits, in their shape.

    grad_output: a number, or with "none" one for each row.
    """
    right = target[..., None] == np.arange(logits.shape[-1])
    grad = np.exp(log_softmax(logits)) - right
    if reduction == "mean":
        grad /= target.size
    return np.asarray(grad_output)[..., None] * grad
