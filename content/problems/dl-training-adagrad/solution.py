import numpy as np


def adagrad_step(
    w: np.ndarray, g: np.ndarray, s: np.ndarray, lr: float, eps: float = 1e-8
) -> tuple[np.ndarray, np.ndarray]:
    """The new weights and the new sums of squared gradients.

    All arrays have the same shape.
    """
    s = s + g**2
    return w - lr * g / (np.sqrt(s) + eps), s
