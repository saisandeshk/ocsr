import numpy as np


def autoencoder_grads(
    X: np.ndarray, W_e: np.ndarray, W_d: np.ndarray
) -> tuple[float, np.ndarray, np.ndarray]:
    """The mean squared error of X W_e W_d, and its gradients.

    X: (N, D). W_e: (D, k). W_d: (k, D).
    """
    ...


def train_autoencoder(
    X: np.ndarray, k: int, steps: int, lr: float, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """Encoder (D, k) and decoder (k, D) after so many steps of gradient descent.

    X: (N, D), columns with mean 0.
    """
    ...


def row_errors(X: np.ndarray, W_e: np.ndarray, W_d: np.ndarray) -> np.ndarray:
    """The sum of the squared errors of each row, (N,)."""
    ...
