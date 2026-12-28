import numpy as np


def softplus(x: np.ndarray) -> np.ndarray:
    """ln(1 + e^x) for each entry, without an overflow."""
    ...


def jsd_estimate(same: np.ndarray, other: np.ndarray) -> float:
    """How good a judge is, from its scores for pairs that belong together
    and for pairs that do not."""
    ...


def infomax(pieces: np.ndarray, summaries: np.ndarray, W: np.ndarray) -> float:
    """The same for all pieces, (N, M, D), and all summaries, (N, G), of a batch,
    with the weights W, (D, G)."""
    ...
