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

    def features(X: np.ndarray) -> np.ndarray:
        return np.concatenate([body(X[i : i + batch]) for i in range(0, len(X), batch)])

    H, Y = features(X), np.eye(classes)[y]
    W = np.zeros((H.shape[1], classes))
    for _ in range(epochs):
        W -= lr * H.T @ (softmax(H @ W) - Y) / len(X)
    return lambda X: np.argmax(features(X) @ W, axis=1)


# Ready to use:


def softmax(Z: np.ndarray) -> np.ndarray:
    """The probabilities of each row of scores, (K, C)."""
    E = np.exp(Z - Z.max(axis=1, keepdims=True))
    return E / E.sum(axis=1, keepdims=True)
