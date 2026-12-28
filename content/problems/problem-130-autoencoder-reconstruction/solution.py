import numpy as np


def autoencoder_grads(
    X: np.ndarray, W_e: np.ndarray, W_d: np.ndarray
) -> tuple[float, np.ndarray, np.ndarray]:
    """The mean squared error of X W_e W_d, and its gradients.

    X: (N, D). W_e: (D, k). W_d: (k, D).
    """
    code = X @ W_e
    error = code @ W_d - X
    slope = 2 * error / X.size
    return float(np.mean(error**2)), X.T @ slope @ W_d.T, code.T @ slope


def train_autoencoder(
    X: np.ndarray, k: int, steps: int, lr: float, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """Encoder (D, k) and decoder (k, D) after so many steps of gradient descent.

    X: (N, D), columns with mean 0.
    """
    D = X.shape[1]
    W_e = 0.1 * rng.normal(size=(D, k))
    W_d = 0.1 * rng.normal(size=(k, D))
    for _ in range(steps):
        _, grad_e, grad_d = autoencoder_grads(X, W_e, W_d)
        W_e, W_d = W_e - lr * grad_e, W_d - lr * grad_d
    return W_e, W_d


def row_errors(X: np.ndarray, W_e: np.ndarray, W_d: np.ndarray) -> np.ndarray:
    """The sum of the squared errors of each row, (N,)."""
    return ((X @ W_e @ W_d - X) ** 2).sum(axis=1)
