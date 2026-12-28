import numpy as np


def gat_scores(H: np.ndarray, W: np.ndarray, a: np.ndarray) -> np.ndarray:
    """The scores of GAT for all pairs of nodes, (N, N).

    H is (N, D), W (D, M), a (2M,).
    """
    asks, answers = np.split(a, 2)
    return _leaky((H @ W @ asks)[:, None] + H @ W @ answers)


def gatv2_scores(H: np.ndarray, W: np.ndarray, a: np.ndarray) -> np.ndarray:
    """The scores of GATv2 for all pairs of nodes, (N, N).

    H is (N, D), W (2D, M), a (M,).
    """
    asks, answers = np.split(W, 2)
    return _leaky((H @ asks)[:, None] + H @ answers) @ a


def attend(
    values: np.ndarray, scores: np.ndarray, A: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The weights of all pairs, (N, N), and the mean of the values, (N, M),
    with these weights."""
    scores = np.where(A + np.eye(len(A)) > 0, scores, -np.inf)
    alpha = np.exp(scores - scores.max(axis=1, keepdims=True))
    alpha = alpha / alpha.sum(axis=1, keepdims=True)
    return alpha, alpha @ values


def _leaky(x: np.ndarray) -> np.ndarray:
    return np.where(x > 0, x, 0.2 * x)
