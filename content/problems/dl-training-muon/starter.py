import numpy as np


def orthogonalize(M: np.ndarray, rounds: int = 5) -> np.ndarray:
    """A matrix (m, n) with the directions of M and all singular values close to 1."""
    ...


def muon_step(
    W: np.ndarray,
    grad: np.ndarray,
    buffer: np.ndarray,
    lr: float = 0.02,
    momentum: float = 0.95,
) -> tuple[np.ndarray, np.ndarray]:
    """The new weights and the new buffer after one step. All have the shape (m, n)."""
    ...
