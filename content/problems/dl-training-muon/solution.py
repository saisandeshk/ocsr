import numpy as np


def orthogonalize(M: np.ndarray, rounds: int = 5) -> np.ndarray:
    """A matrix (m, n) with the directions of M and all singular values close to 1."""
    norm = np.linalg.norm(M)
    if norm == 0:
        return M.copy()
    tall = M.shape[0] > M.shape[1]
    X = (M.T if tall else M) / norm
    for _ in range(rounds):
        S = X @ X.T
        X = 3.4445 * X + S @ (-4.775 * X + 2.0315 * (S @ X))
    return X.T if tall else X


def muon_step(
    W: np.ndarray,
    grad: np.ndarray,
    buffer: np.ndarray,
    lr: float = 0.02,
    momentum: float = 0.95,
) -> tuple[np.ndarray, np.ndarray]:
    """The new weights and the new buffer after one step. All have the shape (m, n)."""
    buffer = momentum * buffer + grad
    return W - lr * orthogonalize(buffer), buffer
