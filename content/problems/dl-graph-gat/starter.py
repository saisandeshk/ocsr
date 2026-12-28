import numpy as np


def gat_scores(H: np.ndarray, W: np.ndarray, a: np.ndarray) -> np.ndarray:
    """The scores of GAT for all pairs of nodes, (N, N).

    H is (N, D), W (D, M), a (2M,).
    """
    ...


def gatv2_scores(H: np.ndarray, W: np.ndarray, a: np.ndarray) -> np.ndarray:
    """The scores of GATv2 for all pairs of nodes, (N, N).

    H is (N, D), W (2D, M), a (M,).
    """
    ...


def attend(
    values: np.ndarray, scores: np.ndarray, A: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The weights of all pairs, (N, N), and the mean of the values, (N, M),
    with these weights."""
    ...
