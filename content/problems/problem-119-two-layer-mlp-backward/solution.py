import numpy as np

from _load import load_solution

forward = load_solution("problem-118-two-layer-mlp-forward").forward


def gradients(
    X: np.ndarray,
    Y: np.ndarray,
    W1: np.ndarray,
    b1: np.ndarray,
    W2: np.ndarray,
    b2: np.ndarray,
) -> tuple[float, tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """The error and its gradients for W1, b1, W2, b2, in their shapes.

    X: (N, D), Y: (N, K).
    """
    hidden, output = forward(X, W1, b1, W2, b2)
    loss = ((output - Y) ** 2).sum() / (2 * len(X))
    at_output = (output - Y) / len(X)
    at_hidden = at_output @ W2 * (hidden > 0)
    return float(loss), (
        at_hidden.T @ X,
        at_hidden.sum(axis=0),
        at_output.T @ hidden,
        at_output.sum(axis=0),
    )
