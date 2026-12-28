import numpy as np


def focal_loss(logits: np.ndarray, labels: np.ndarray, gamma: float = 2.0) -> float:
    """The mean of -(1 - p)^gamma ln p, with p the probability of the right answer.

    Both arrays have the same shape.
    """
    ...


def focal_gradient(
    logits: np.ndarray, labels: np.ndarray, gamma: float = 2.0
) -> np.ndarray:
    """The gradient of the focal loss with respect to every score,
    in the shape of `logits`."""
    ...
