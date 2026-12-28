import numpy as np


def relief_weights(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """How much more each column differs in the closest stranger than in the closest
    friend, (D,). X: (N, D), y: (N,)."""
    ...
