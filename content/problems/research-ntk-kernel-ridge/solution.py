import numpy as np


def predict(K: np.ndarray, y: np.ndarray, K_new: np.ndarray, lam: float) -> np.ndarray:
    """The predictions for new examples, (M,). K: (N, N), y: (N,), K_new: (M, N)."""
    return K_new @ np.linalg.solve(K + lam * np.eye(len(y)), y)


def left_out_errors(K: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    """For each example, its target minus the prediction from all the others, (N,)."""
    inverse = np.linalg.inv(K + lam * np.eye(len(y)))
    return inverse @ y / np.diag(inverse)
