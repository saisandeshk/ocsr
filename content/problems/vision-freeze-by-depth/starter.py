from collections.abc import Callable

import numpy as np


def train_head(
    body: Callable[[np.ndarray], np.ndarray],
    X: np.ndarray,
    y: np.ndarray,
    classes: int,
    epochs: int,
    lr: float,
    batch: int = 64,
) -> Callable[[np.ndarray], np.ndarray]:
    """A function from K pictures to K classes: the frozen body,
    and a head that was trained on its features.

    body: K pictures to (K, D). X: N pictures. y: (N,), 0 to classes - 1.
    """
    ...


# Ready to use:


def softmax(Z: np.ndarray) -> np.ndarray:
    """The probabilities of each row of scores, (K, C)."""
    E = np.exp(Z - Z.max(axis=1, keepdims=True))
    return E / E.sum(axis=1, keepdims=True)
