import numpy as np


def predict(K: np.ndarray, y: np.ndarray, K_new: np.ndarray, lam: float) -> np.ndarray:
    """The predictions for new examples, (M,). K: (N, N), y: (N,), K_new: (M, N)."""
    ...


def left_out_errors(K: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    """For each example, its target minus the prediction from all the others, (N,)."""
    ...
