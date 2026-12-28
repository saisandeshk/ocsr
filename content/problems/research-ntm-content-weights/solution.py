import numpy as np


def address(
    M: np.ndarray,
    w: np.ndarray,
    key: np.ndarray,
    beta: float,
    gate: float,
    shift: np.ndarray,
    gamma: float,
) -> np.ndarray:
    """The next address (N,): by content or from the last one w (N,),
    moved by at most one row, and sharpened.

    M: (N, D). key: (D,). shift: (3,), the probabilities to go one row back,
    to stay and to go one row on.
    """
    alike = M @ key / (np.linalg.norm(M, axis=1) * np.linalg.norm(key) + 1e-8)
    content = np.exp(beta * (alike - alike.max()))
    w = gate * content / content.sum() + (1 - gate) * w
    w = sum(p * np.roll(w, step) for p, step in zip(shift, (-1, 0, 1)))
    w = w**gamma
    return w / w.sum()


def read(M: np.ndarray, w: np.ndarray) -> np.ndarray:
    """The mean of the rows of M (N, D) with the weights w (N,). Returns (D,)."""
    return w @ M


def write(
    M: np.ndarray, w: np.ndarray, erase: np.ndarray, add: np.ndarray
) -> np.ndarray:
    """The memory (N, D) after erasing and adding at the address w (N,).

    erase, add: (D,).
    """
    return M * (1 - np.outer(w, erase)) + np.outer(w, add)
