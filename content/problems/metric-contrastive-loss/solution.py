import numpy as np


def _apart(Z: np.ndarray, pairs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The arrows from the second to the first of each pair, (P, K),
    and their lengths, (P,)."""
    arrows = Z[pairs[:, 0]] - Z[pairs[:, 1]]
    return arrows, np.linalg.norm(arrows, axis=1)


def contrastive_loss(
    Z: np.ndarray, pairs: np.ndarray, same: np.ndarray, margin: float = 1.0
) -> float:
    """The mean loss of the pairs.

    Z: (N, K), places. pairs: (P, 2), row numbers. same: (P,) of bool.
    """
    _, d = _apart(Z, pairs)
    misses = np.where(same, d, np.maximum(0, margin - d))
    return float((misses**2).mean())


def contrastive_gradient(
    Z: np.ndarray, pairs: np.ndarray, same: np.ndarray, margin: float = 1.0
) -> np.ndarray:
    """The slope of the mean loss for each place, (N, K)."""
    arrows, d = _apart(Z, pairs)
    push = -np.maximum(0, margin - d) / np.where(d > 0, d, 1)
    pull = 2 * np.where(same, 1, push)[:, None] * arrows / len(pairs)
    G = np.zeros(Z.shape)
    np.add.at(G, pairs[:, 0], pull)
    np.add.at(G, pairs[:, 1], -pull)
    return G
